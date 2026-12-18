from pydantic import BaseModel, ConfigDict, Field


class CandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    yoe: int
    notes: str | None
    resume_text: str | None


class CandidateSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    yoe: int


class CandidateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    yoe: int = Field(ge=0, le=60)
    notes: str | None = Field(default=None, max_length=15000)
    resume_text: str | None = Field(default=None, max_length=15000)


class CandidateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    yoe: int | None = Field(default=None, ge=0, le=60)
    notes: str | None = Field(default=None, max_length=15000)
    resume_text: str | None = Field(default=None, max_length=15000)
