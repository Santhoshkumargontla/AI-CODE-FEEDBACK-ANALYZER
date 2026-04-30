import json
import logging
from typing import List

import google.generativeai as genai
from fastapi import HTTPException, status

from config import get_settings
from models.project import CodeAnalysis, AIEvaluation

logger = logging.getLogger(__name__)

# Gemini model to use
GEMINI_MODEL = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = """You are an expert software engineering judge evaluating hackathon projects.
You will be given a problem statement and information about a submitted project.
Your task is to evaluate how well the project addresses the problem statement.

You MUST respond with a single valid JSON object matching this exact schema:
{
  "project_summary": "<string: 2-4 sentence overview of what the project does>",
  "features_implemented": ["<string>", ...],
  "missing_features": ["<string>", ...],
  "strengths": ["<string>", ...],
  "weaknesses": ["<string>", ...]
}

Rules:
- features_implemented: list every feature from the problem statement that the project addresses
- missing_features: list every feature from the problem statement that is absent or incomplete
- strengths: list notable technical or design strengths (code quality, architecture, creativity)
- weaknesses: list concrete technical or design weaknesses
- All arrays must contain at least one item; use ["None identified"] if truly empty
- Do not include any text outside the JSON object
- Do not wrap the JSON in markdown code blocks"""


def build_prompt(
    problem_statement: str,
    analysis: CodeAnalysis,
    sample_files: List[dict],
) -> List[dict]:
    """
    Assemble the messages list (compatible format for both OpenAI and Gemini adapters).
    Returns a list of message dicts with 'role' and 'content'.
    """
    languages_summary = ", ".join(
        f"{ls.language} ({ls.file_count} files)" for ls in analysis.languages
    ) or "None detected"

    dir_structure = ", ".join(analysis.directory_structure) or "No subdirectories"

    readme_section = ""
    if analysis.has_readme and analysis.readme_content:
        readme_section = f"\n## README\n{analysis.readme_content[:2000]}"

    file_samples_section = ""
    if sample_files:
        parts = []
        for sf in sample_files:
            parts.append(f"### {sf['path']}\n```\n{sf['content']}\n```")
        file_samples_section = "\n## Source File Samples\n" + "\n\n".join(parts)

    user_message = f"""## Problem Statement
{problem_statement}

## Project Structure
- Total files: {analysis.total_files}
- Total lines of code: {analysis.total_lines}
- Languages detected: {languages_summary}
- Directory structure: {dir_structure}
{readme_section}
{file_samples_section}"""

    return [
        {"role": "system", "content": SYSTEM_INSTRUCTION},
        {"role": "user", "content": user_message},
    ]


async def call_openai(messages: List[dict]) -> dict:
    """
    Call Gemini API (drop-in replacement for the OpenAI call).
    Retries once on failure. Raises HTTP 502 after second failure.
    """
    settings = get_settings()

    # Configure Gemini with the API key
    genai.configure(api_key=settings.gemini_api_key)

    # Extract system instruction and user prompt from messages
    system_text = ""
    user_text = ""
    for msg in messages:
        if msg["role"] == "system":
            system_text = msg["content"]
        elif msg["role"] == "user":
            user_text = msg["content"]

    # Use Gemini's native system_instruction for better adherence
    model = genai.GenerativeModel(
        model_name=GEMINI_MODEL,
        system_instruction=system_text,
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json",
            temperature=0,        # 0 = fully deterministic, same input → same output
            top_p=1,
            top_k=1,
        ),
    )

    for attempt in range(2):
        try:
            response = model.generate_content(user_text)
            raw_text = response.text.strip()

            # Strip markdown code fences if Gemini wraps the JSON
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
                raw_text = raw_text.strip()

            return json.loads(raw_text)

        except json.JSONDecodeError as e:
            logger.warning("Gemini response JSON parse failed (attempt %d): %s", attempt + 1, e)
            if attempt == 1:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI evaluation failed after retry",
                ) from e
        except Exception as e:
            logger.warning("Gemini call attempt %d failed: %s", attempt + 1, e)
            if attempt == 1:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"AI evaluation failed after retry: {str(e)}",
                ) from e

    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="AI evaluation failed after retry",
    )


def parse_ai_response(raw: dict) -> AIEvaluation:
    """
    Extract all 5 required fields from the Gemini response.
    Substitutes "" or [] for missing/null fields and logs warnings.
    """
    def get_str(key: str) -> str:
        val = raw.get(key)
        if not isinstance(val, str) or not val:
            logger.warning("AI response missing or invalid field '%s', substituting empty string", key)
            return ""
        return val

    def get_list(key: str) -> List[str]:
        val = raw.get(key)
        if not isinstance(val, list):
            logger.warning("AI response missing or invalid field '%s', substituting empty list", key)
            return []
        return [str(item) for item in val]

    project_summary = get_str("project_summary") or "No summary provided"

    return AIEvaluation(
        project_summary=project_summary,
        features_implemented=get_list("features_implemented"),
        missing_features=get_list("missing_features"),
        strengths=get_list("strengths"),
        weaknesses=get_list("weaknesses"),
    )
