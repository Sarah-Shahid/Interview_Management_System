from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.session import get_db
from app.schemas.settings import SettingsOut, SettingsUpdate
from app.services import settings_service

router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[Depends(require_admin)])


@router.get("", response_model=SettingsOut)
def get_settings(db: Session = Depends(get_db)) -> SettingsOut:
    return settings_service.get_settings(db)


@router.patch("", response_model=SettingsOut)
def update_settings(data: SettingsUpdate, db: Session = Depends(get_db)) -> SettingsOut:
    return settings_service.update_settings(db, data)
