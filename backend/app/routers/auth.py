from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.security import (
    clear_auth_cookie,
    create_access_token,
    get_current_user,
    set_auth_cookie,
)
from app.db.session import get_db
from app.models.user import User
from app.repositories import settings_repository
from app.schemas.user import LoginRequest, MeOut, UserOut
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=UserOut)
def login(data: LoginRequest, response: Response, db: Session = Depends(get_db)) -> User:
    user = auth_service.login(db, data.email, data.password)
    set_auth_cookie(response, create_access_token(user.id))
    return user


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    clear_auth_cookie(response)


@router.get("/me", response_model=MeOut)
def me(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> MeOut:
    settings = settings_repository.get(db)
    return MeOut(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        active=user.active,
        ai_enabled=settings.ai_enabled,
    )
