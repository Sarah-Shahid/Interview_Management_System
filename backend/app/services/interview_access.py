from app.core.errors import ForbiddenError
from app.models.interview import Interview
from app.models.user import User


def require_owner(interview: Interview, user: User) -> None:
    if interview.interviewer_id != user.id:
        raise ForbiddenError("Only the interview's owner can change it.")


def require_read_access(interview: Interview, user: User) -> None:
    if user.role != "Admin" and interview.interviewer_id != user.id:
        raise ForbiddenError("You cannot view this interview.")
