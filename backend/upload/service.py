import os
import hashlib
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, UploadFile, status
from bson import ObjectId

from config import get_settings
from database import get_projects_collection
from models.project import ProjectDocument, ErrorDetail, CodeAnalysis, AIEvaluation, Scores

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
ALLOWED_MIME_TYPES = {"application/zip", "application/x-zip-compressed", "application/octet-stream"}

SCORE_WEIGHTS = {
    "problem_match": 0.30,
    "code_quality": 0.20,
    "execution_structure": 0.25,
    "documentation": 0.10,
    "innovation": 0.15,
}


def _compute_content_hash(content: bytes, problem_statement: str) -> str:
    """SHA-256 hash of ZIP bytes + problem statement for cache lookup."""
    h = hashlib.sha256()
    h.update(content)
    h.update(problem_statement.strip().lower().encode("utf-8"))
    return h.hexdigest()


async def upload_project(file: UploadFile, problem_statement: str, user_id: str) -> str:
    """
    Validate, store, and register a ZIP upload.
    If an identical ZIP + problem_statement was already evaluated (completed),
    returns the cached project_id instead of re-running the pipeline.
    """
    settings = get_settings()

    # Validate file extension
    filename = file.filename or ""
    if not filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Only .zip files are accepted.",
        )

    # Read file content to check size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds the 50 MB limit.",
        )

    # Validate MIME type (also accept octet-stream as browsers may send it)
    content_type = file.content_type or ""
    if content_type not in ALLOWED_MIME_TYPES and not filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Only .zip files are accepted.",
        )

    # Compute content hash for cache lookup
    content_hash = _compute_content_hash(content, problem_statement)

    # Check if an identical evaluation already exists for this user
    projects = get_projects_collection()
    existing = await projects.find_one({
        "user_id": user_id,
        "content_hash": content_hash,
        "status": "completed",
    })
    if existing:
        logger.info("Cache hit for content_hash=%s, returning project_id=%s", content_hash, existing["_id"])
        return str(existing["_id"])

    # Generate project ID and create storage directory
    project_id = str(ObjectId())
    project_dir = os.path.join(settings.upload_dir, project_id)
    os.makedirs(project_dir, exist_ok=True)

    # Save ZIP file
    file_path = os.path.join(project_dir, "project.zip")
    with open(file_path, "wb") as f:
        f.write(content)

    # Insert project document into MongoDB
    project = ProjectDocument(
        user_id=user_id,
        problem_statement=problem_statement,
        file_path=file_path,
        status="pending",
        uploaded_at=datetime.now(timezone.utc),
    )
    doc = project.to_mongo()
    doc["_id"] = ObjectId(project_id)
    doc["content_hash"] = content_hash
    await projects.insert_one(doc)

    return project_id


async def get_result(project_id: str, user_id: str) -> dict:
    """
    Retrieve a project result by ID, scoped to the authenticated user.
    Returns a dict with status and evaluation data.
    """
    projects = get_projects_collection()

    try:
        oid = ObjectId(project_id)
    except Exception:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    doc = await projects.find_one({"_id": oid})

    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    # Ownership check
    if doc.get("user_id") != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    project_status = doc.get("status", "pending")

    base = {
        "project_id": str(doc["_id"]),
        "status": project_status,
        "uploaded_at": doc.get("uploaded_at", "").isoformat() if doc.get("uploaded_at") else None,
        "problem_statement": doc.get("problem_statement", ""),
    }

    if project_status == "processing":
        return base

    if project_status == "failed":
        base["error"] = doc.get("error")
        return base

    if project_status == "completed":
        base["code_analysis"] = doc.get("code_analysis")
        base["ai_evaluation"] = doc.get("ai_evaluation")
        base["scores"] = doc.get("scores")
        return base

    return base


async def trigger_analysis(project_id: str, user_id: str) -> str:
    """
    Orchestrate the full analysis pipeline for a project.
    Returns the project_id on success.
    """
    from pipeline.zip_processor import extract_zip, catalogue_files, detect_languages
    from pipeline.code_analyzer import (
        count_files_lines,
        detect_readme,
        map_directory_structure,
        select_sample_files,
    )
    from pipeline.ai_evaluator import build_prompt, call_openai, parse_ai_response
    from pipeline.scoring_engine import compute_scores

    projects = get_projects_collection()

    try:
        oid = ObjectId(project_id)
    except Exception:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    doc = await projects.find_one({"_id": oid})
    if not doc or doc.get("user_id") != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    # Set status to processing
    await projects.update_one({"_id": oid}, {"$set": {"status": "processing"}})

    settings = get_settings()
    file_path = doc["file_path"]
    problem_statement = doc["problem_statement"]
    extract_dir = os.path.join(settings.upload_dir, project_id, "extracted")

    async def fail(stage: str, message: str) -> None:
        await projects.update_one(
            {"_id": oid},
            {"$set": {
                "status": "failed",
                "error": {"stage": stage, "message": message},
            }},
        )

    # Stage 1: ZIP Processor
    try:
        extract_zip(file_path, extract_dir)
        file_entries = catalogue_files(extract_dir)
        language_stats = detect_languages(file_entries)
    except Exception as e:
        await fail("zip_processor", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Pipeline failed at stage: zip_processor. Error: {e}",
        )

    # Stage 2: Code Analyzer
    try:
        total_files, total_lines = count_files_lines(file_entries, extract_dir)
        has_readme, readme_content = detect_readme(file_entries, extract_dir)
        directory_structure = map_directory_structure(extract_dir)
        sample_files = select_sample_files(file_entries, extract_dir)

        code_analysis_data = {
            "total_files": total_files,
            "total_lines": total_lines,
            "languages": [ls.model_dump() for ls in language_stats],
            "has_readme": has_readme,
            "readme_content": readme_content,
            "directory_structure": directory_structure,
            "top_files": [fe.model_dump() for fe in file_entries[:20]],
        }
        code_analysis = CodeAnalysis(**code_analysis_data)

        await projects.update_one(
            {"_id": oid},
            {"$set": {"code_analysis": code_analysis_data}},
        )
    except Exception as e:
        await fail("code_analyzer", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Pipeline failed at stage: code_analyzer. Error: {e}",
        )

    # Stage 3: AI Evaluator
    try:
        prompt_messages = build_prompt(problem_statement, code_analysis, sample_files)
        raw_response = await call_openai(prompt_messages)
        ai_eval = parse_ai_response(raw_response)

        ai_eval_data = ai_eval.model_dump()
        await projects.update_one(
            {"_id": oid},
            {"$set": {"ai_evaluation": ai_eval_data}},
        )
    except HTTPException:
        await fail("ai_evaluator", "AI evaluation failed after retry")
        raise
    except Exception as e:
        await fail("ai_evaluator", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Pipeline failed at stage: ai_evaluator. Error: {e}",
        )

    # Stage 4: Scoring Engine
    try:
        scores = compute_scores(ai_eval, code_analysis, problem_statement)
        scores_data = scores.model_dump()
        await projects.update_one(
            {"_id": oid},
            {"$set": {"scores": scores_data, "status": "completed"}},
        )
    except Exception as e:
        await fail("scoring_engine", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Pipeline failed at stage: scoring_engine. Error: {e}",
        )

    return project_id


async def update_scores(project_id: str, user_id: str, scores: dict) -> dict:
    """
    Allow the user to manually override category scores.
    Recomputes the weighted total from the edited values.
    Clamps all values to [0, 100].
    """
    projects = get_projects_collection()

    try:
        oid = ObjectId(project_id)
    except Exception:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    doc = await projects.find_one({"_id": oid})
    if not doc or doc.get("user_id") != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    if doc.get("status") != "completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Project is not completed yet")

    # Clamp each category score to [0, 100]
    def clamp(v: float) -> float:
        return max(0.0, min(100.0, float(v)))

    updated = {
        "problem_match": clamp(scores.get("problem_match", doc["scores"]["problem_match"])),
        "code_quality": clamp(scores.get("code_quality", doc["scores"]["code_quality"])),
        "execution_structure": clamp(scores.get("execution_structure", doc["scores"]["execution_structure"])),
        "documentation": clamp(scores.get("documentation", doc["scores"]["documentation"])),
        "innovation": clamp(scores.get("innovation", doc["scores"]["innovation"])),
    }

    # Recompute weighted total
    updated["total"] = round(
        updated["problem_match"] * SCORE_WEIGHTS["problem_match"]
        + updated["code_quality"] * SCORE_WEIGHTS["code_quality"]
        + updated["execution_structure"] * SCORE_WEIGHTS["execution_structure"]
        + updated["documentation"] * SCORE_WEIGHTS["documentation"]
        + updated["innovation"] * SCORE_WEIGHTS["innovation"],
        1,
    )

    await projects.update_one({"_id": oid}, {"$set": {"scores": updated}})
    return updated
