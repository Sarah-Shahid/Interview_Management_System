from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import ROLES
from app.core.errors import ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.user import User
from app.repositories import user_repository
from app.schemas.user import UserCreate, UserUpdate


def list_users(db: Session, page: int, page_size: int) -> tuple[list[User], int]:
    return user_repository.list_users(db, page, page_size)


def create_user(db: Session, data: UserCreate) -> User:
    if data.role not in ROLES:
        raise ConflictError(f"role must be one of {ROLES}")
    user = User(
        name=data.name,
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        role=data.role,
        active=True,
    )
    try:
        user_repository.create(db, user)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("A user with this email already exists.") from exc
    return user


def update_user(db: Session, user_id: int, data: UserUpdate) -> User:
    user = user_repository.get_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    if data.name is not None:
        user.name = data.name
    if data.email is not None:
        user.email = data.email.lower()
    if data.password is not None:
        user.password_hash = hash_password(data.password)
    if data.role is not None:
        if data.role not in ROLES:
            raise ConflictError(f"role must be one of {ROLES}")
        user.role = data.role
    if data.active is not None:
        user.active = data.active
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("A user with this email already exists.") from exc
    return user
