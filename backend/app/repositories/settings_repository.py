from sqlalchemy.orm import Session

from app.models.settings import Settings


def get(db: Session) -> Settings:
    settings = db.get(Settings, 1)
    if settings is None:
        raise RuntimeError("settings row is missing; the initial migration seeds it")
    return settings
