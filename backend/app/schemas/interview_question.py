from pydantic import BaseModel, ConfigDict, Field

from app.schemas.question import QuestionOut


class RecommendationReasons(BaseModel):
    matched_tags: list[str]
    difficulty: str
    estimated_minutes: int
    freshness: float


class InterviewQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_id: int
    question_id: int | None
    adhoc_text: str | None
    order_no: int
    status: str
    rating: int | None
    notes: str | None
    question: QuestionOut | None = None
    reasons: RecommendationReasons | None = None


class InterviewQuestionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    notes: str | None = Field(default=None, max_length=15000)
