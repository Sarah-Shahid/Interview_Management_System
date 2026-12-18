from sqlalchemy.orm import Session

from app.core.errors import InvalidCredentialsError
from app.core.security import verify_password
from app.models.user import User
from app.repositories import user_repository


def login(db: Session, email: str, password: str) -> User:
    user = user_repository.get_by_email(db, email.lower())
    if user is None or not user.active or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError("Email or password is incorrect.")
    return user
