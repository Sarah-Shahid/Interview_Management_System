import json

from sqlalchemy.orm import Session

from app.repositories import settings_repository
from app.schemas.settings import ScoreWeights, SettingsOut, SettingsUpdate


def get_settings(db: Session) -> SettingsOut:
    settings = settings_repository.get(db)
    return SettingsOut(
        score_weights=ScoreWeights(**json.loads(settings.score_weights)),
        freshness_window_days=settings.freshness_window_days,
        ai_enabled=settings.ai_enabled,
    )


def update_settings(db: Session, data: SettingsUpdate) -> SettingsOut:
    settings = settings_repository.get(db)
    if data.score_weights is not None:
        settings.score_weights = json.dumps(data.score_weights.model_dump())
    if data.freshness_window_days is not None:
        settings.freshness_window_days = data.freshness_window_days
    if data.ai_enabled is not None:
        settings.ai_enabled = data.ai_enabled
    db.commit()
    return get_settings(db)
