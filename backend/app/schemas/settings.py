from pydantic import BaseModel, ConfigDict, Field, model_validator


class ScoreWeights(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill: float = Field(ge=0, le=1)
    difficulty: float = Field(ge=0, le=1)
    freshness: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def _sum_to_one(self) -> "ScoreWeights":
        total = round(self.skill + self.difficulty + self.freshness, 4)
        if total != 1.0:
            raise ValueError("Score weights must sum to 1.")
        return self


class SettingsOut(BaseModel):
    score_weights: ScoreWeights
    freshness_window_days: int
    ai_enabled: bool


class SettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score_weights: ScoreWeights | None = None
    freshness_window_days: int | None = Field(default=None, ge=0)
    ai_enabled: bool | None = None
