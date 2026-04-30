from pydantic import BaseModel
from typing import Optional
from models.project import CodeAnalysis, AIEvaluation, Scores, ErrorDetail


class UploadResponse(BaseModel):
    project_id: str


class AnalyzeRequest(BaseModel):
    project_id: str


class AnalyzeResponse(BaseModel):
    project_id: str
    status: str


class ResultResponse(BaseModel):
    project_id: str
    status: str
    uploaded_at: Optional[str] = None
    problem_statement: Optional[str] = None
    code_analysis: Optional[CodeAnalysis] = None
    ai_evaluation: Optional[AIEvaluation] = None
    scores: Optional[Scores] = None
    error: Optional[ErrorDetail] = None
