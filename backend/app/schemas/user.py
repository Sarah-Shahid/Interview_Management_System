from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import EmailAddress


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    active: bool


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    email: EmailAddress
    password: str = Field(min_length=8, max_length=72)
    role: str


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailAddress | None = None
    password: str | None = Field(default=None, min_length=8, max_length=72)
    role: str | None = None
    active: bool | None = None


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailAddress
    password: str


class MeOut(UserOut):
    ai_enabled: bool
