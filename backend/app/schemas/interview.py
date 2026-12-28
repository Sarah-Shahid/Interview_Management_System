from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.schemas.interview_question import InterviewQuestionOut


class InterviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    interviewer_id: int
    role: str
    tech_stacks: list[str]
    length_minutes: int
    status: str
    start_time: datetime | None
    end_time: datetime | None
    candidate_name: str
    interviewer_name: str

    @field_validator("start_time", "end_time")
    @classmethod
    def _mark_utc(cls, value: datetime | None) -> datetime | None:
        # MySQL DATETIME drops the zone; all stored values are UTC.
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


class InterviewDetailOut(InterviewOut):
    questions: list[InterviewQuestionOut]
    total_minutes: int


class InterviewCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_id: int
    role: str = Field(min_length=1, max_length=100)
    tech_stacks: list[Annotated[str, StringConstraints(max_length=50)]] = Field(min_length=1)
    length_minutes: int = Field(ge=1, le=480)


class InterviewUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str | None = Field(default=None, min_length=1, max_length=100)
    tech_stacks: list[Annotated[str, StringConstraints(max_length=50)]] | None = Field(
        default=None, min_length=1
    )
    length_minutes: int | None = Field(default=None, ge=1, le=480)


class RecommendationResult(BaseModel):
    interview: InterviewDetailOut
    scores: dict[int, float]
    shortage: bool


class AddQuestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: int | None = None
    adhoc_text: str | None = Field(default=None, max_length=15000)


class ReplacementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: int


class ReorderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[int]