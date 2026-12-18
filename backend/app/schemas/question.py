from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    category: str
    difficulty: str
    min_yoe: int | None
    max_yoe: int | None
    expected_points: str | None
    follow_ups: str | None
    estimated_minutes: int
    active: bool
    tags: list[str]
    last_used_at: datetime | None = None


class QuestionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=15000)
    category: str
    difficulty: str
    min_yoe: int = Field(ge=0, le=60)
    max_yoe: int = Field(ge=0, le=60)
    tags: list[str] = Field(default_factory=list)
    expected_points: str | None = Field(default=None, max_length=15000)
    follow_ups: str | None = Field(default=None, max_length=15000)
    estimated_minutes: int = Field(ge=1, le=480)

    @model_validator(mode="after")
    def _yoe_range(self) -> "QuestionCreate":
        if self.min_yoe > self.max_yoe:
            raise ValueError("min_yoe must not be greater than max_yoe.")
        return self


class QuestionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str | None = Field(default=None, min_length=1, max_length=15000)
    category: str | None = None
    difficulty: str | None = None
    min_yoe: int | None = Field(default=None, ge=0, le=60)
    max_yoe: int | None = Field(default=None, ge=0, le=60)
    tags: list[str] | None = None
    expected_points: str | None = Field(default=None, max_length=15000)
    follow_ups: str | None = Field(default=None, max_length=15000)
    estimated_minutes: int | None = Field(default=None, ge=1, le=480)
    active: bool | None = None


class RejectedRow(BaseModel):
    row: int
    reason: str


class CsvImportResult(BaseModel):
    imported: int
    rejected: list[RejectedRow]
