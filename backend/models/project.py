from __future__ import annotations
from typing import Optional, List, Annotated
from datetime import datetime
from pydantic import BaseModel, Field, GetCoreSchemaHandler
from pydantic_core import core_schema
from bson import ObjectId


class PyObjectId(str):
    """Custom type that accepts MongoDB ObjectId and serializes it to string."""

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source_type: type, handler: GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        return core_schema.no_info_plain_validator_function(
            cls.validate,
            serialization=core_schema.to_string_ser_schema(),
        )

    @classmethod
    def validate(cls, v: object) -> str:
        if isinstance(v, ObjectId):
            return str(v)
        if isinstance(v, str) and ObjectId.is_valid(v):
            return v
        raise ValueError(f"Invalid ObjectId: {v!r}")


class LanguageStat(BaseModel):
    language: str
    file_count: int


class FileEntry(BaseModel):
    path: str
    extension: str
    size_bytes: int


class CodeAnalysis(BaseModel):
    total_files: int = 0
    total_lines: int = 0
    languages: List[LanguageStat] = Field(default_factory=list)
    has_readme: bool = False
    readme_content: str = ""
    directory_structure: List[str] = Field(default_factory=list)
    top_files: List[FileEntry] = Field(default_factory=list)


class AIEvaluation(BaseModel):
    project_summary: str = ""
    features_implemented: List[str] = Field(default_factory=list)
    missing_features: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)


class Scores(BaseModel):
    problem_match: float = 0.0
    code_quality: float = 0.0
    execution_structure: float = 0.0
    documentation: float = 0.0
    innovation: float = 0.0
    total: float = 0.0


class ErrorDetail(BaseModel):
    stage: str
    message: str


class ProjectDocument(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    user_id: str
    problem_statement: str
    file_path: str
    status: str = "pending"
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    error: Optional[ErrorDetail] = None
    code_analysis: Optional[CodeAnalysis] = None
    ai_evaluation: Optional[AIEvaluation] = None
    scores: Optional[Scores] = None

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
    }

    def to_mongo(self) -> dict:
        """Return dict suitable for MongoDB insertion (excludes id)."""
        data = self.model_dump(by_alias=True, exclude_none=True)
        data.pop("_id", None)
        return data

    def to_response(self) -> dict:
        """Return dict suitable for API response (id as string, no _id)."""
        data = self.model_dump(by_alias=False, exclude_none=True)
        if self.id:
            data["project_id"] = self.id
        return data
