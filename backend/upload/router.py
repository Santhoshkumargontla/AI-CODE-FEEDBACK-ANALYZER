from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel
from auth.dependencies import get_current_user
from upload.models import UploadResponse, AnalyzeRequest, AnalyzeResponse
from upload.service import upload_project, get_result, trigger_analysis, update_scores

router = APIRouter()


class ScoresUpdateRequest(BaseModel):
    problem_match: float
    code_quality: float
    execution_structure: float
    documentation: float
    innovation: float


@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload(
    file: UploadFile = File(...),
    problem_statement: str = Form(...),
    user_id: str = Depends(get_current_user),
) -> UploadResponse:
    """Upload a ZIP project file with a problem statement."""
    project_id = await upload_project(file, problem_statement, user_id)
    return UploadResponse(project_id=project_id)


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    request: AnalyzeRequest,
    user_id: str = Depends(get_current_user),
) -> AnalyzeResponse:
    """Trigger the full analysis pipeline for an uploaded project."""
    project_id = await trigger_analysis(request.project_id, user_id)
    return AnalyzeResponse(project_id=project_id, status="completed")


@router.get("/result/{project_id}")
async def result(
    project_id: str,
    user_id: str = Depends(get_current_user),
) -> dict:
    """Retrieve the evaluation result for a project."""
    return await get_result(project_id, user_id)


@router.patch("/result/{project_id}/scores")
async def patch_scores(
    project_id: str,
    request: ScoresUpdateRequest,
    user_id: str = Depends(get_current_user),
) -> dict:
    """Manually override rubric scores for a completed project."""
    updated = await update_scores(project_id, user_id, request.model_dump())
    return {"scores": updated}
