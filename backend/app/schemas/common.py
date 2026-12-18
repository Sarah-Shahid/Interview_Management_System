from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, StringConstraints

T = TypeVar("T")

# Pydantic's own constrained-string type, so an email address is validated
# without the optional email-validator package (not in TECH_STACK.md's list).
EmailAddress = Annotated[
    str, StringConstraints(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
]


class Page(BaseModel, Generic[T]):  # noqa: UP046 (pydantic v2 generics need this form)
    items: list[T]
    total: int
    page: int
    page_size: int
