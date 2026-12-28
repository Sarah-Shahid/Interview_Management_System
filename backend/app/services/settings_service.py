from sqlalchemy.orm import Session

from app.repositories import settings_repository
from app.schemas.settings import ScoreWeights, SettingsOut, SettingsUpdate


def get_settings(db: Session) -> SettingsOut:
    settings = settings_repository.get(db)
    return SettingsOut(
        score_weights=ScoreWeights(
            skill=settings.skill_weight,
            difficulty=settings.difficulty_weight,
            freshness=settings.freshness_weight,
        ),
        freshness_window_days=settings.freshness_window_days,
        ai_enabled=settings.ai_enabled,
    )


def update_settings(db: Session, data: SettingsUpdate) -> SettingsOut:
    settings = settings_repository.get(db)
    if data.score_weights is not None:
        settings.skill_weight = data.score_weights.skill
        settings.difficulty_weight = data.score_weights.difficulty
        settings.freshness_weight = data.score_weights.freshness
    if data.freshness_window_days is not None:
        settings.freshness_window_days = data.freshness_window_days
    if data.ai_enabled is not None:
        settings.ai_enabled = data.ai_enabled
    db.commit()
    return get_settings(db)
