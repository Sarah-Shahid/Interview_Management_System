from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Point = Annotated[str, StringConstraints(max_length=500)]


class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_id: int
    skill_ratings: dict[str, float]
    strengths: list[str]
    gaps: list[str]
    overall_rating: int | None
    final_text: str | None
    ai_assisted: bool


class FeedbackUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strengths: list[Point]
    gaps: list[Point]
    overall_rating: int = Field(ge=1, le=5)
    final_text: str = Field(min_length=1, max_length=15000)
    ai_assisted: bool = False
