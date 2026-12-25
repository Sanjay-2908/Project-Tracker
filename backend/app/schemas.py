from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, TypeAdapter, field_validator

AccountType = Literal["admin", "manager", "engineer"]
Role = Literal["manager", "lead", "engineer"]
Status = Literal["todo", "in_progress", "blocked", "done"]
Priority = Literal["low", "medium", "high"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Exact(BaseModel):
    """For bodies with passwords: nothing is trimmed."""
    model_config = ConfigDict(extra="forbid")


class Email(Strict):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def lower(cls, v: str) -> str:
        return v.lower()


class Login(Email):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    password: str = Field(max_length=200)


class SsoAssertion(Exact):
    email: str = Field(max_length=254)
    name: str = Field(max_length=300)
    expires: int
    signature: str = Field(max_length=64)


class PasswordChange(Exact):
    current: str = Field(max_length=200)
    new: str = Field(min_length=10, max_length=200)


class UserIn(Email):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    name: str = Field(min_length=1, max_length=120)
    _name = field_validator("name", mode="before")(lambda v: v.strip() if isinstance(v, str) else v)
    password: str = Field(min_length=10, max_length=200)
    account_type: AccountType = "engineer"


class UserPatch(Exact):
    name: str | None = Field(None, min_length=1, max_length=120)
    password: str | None = Field(None, min_length=10, max_length=200)
    account_type: AccountType | None = None
    active: bool | None = None


class ProjectIn(Strict):
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field("", max_length=20000)


class Change(Strict):
    """Base for edits to versioned items."""
    base_version: int
    change_note: str = Field("", max_length=300)


class ProjectPatch(Change):
    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=20000)
    status: Literal["active", "on_hold", "completed"] | None = None


class InviteIn(Email):
    role: Role = "engineer"


class MemberPatch(Strict):
    role: Role


class ActivityIn(Strict):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field("", max_length=20000)
    owner_id: int | None = None
    start_date: date | None = None
    due_date: date | None = None
    status: Status = "todo"
    percent: int = Field(0, ge=0, le=100)
    priority: Priority = "medium"


class ActivityPatch(Change):
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=20000)
    owner_id: int | None = None
    start_date: date | None = None
    due_date: date | None = None
    status: Status | None = None
    percent: int | None = Field(None, ge=0, le=100)
    priority: Priority | None = None
    archived: bool | None = None


class Restore(Strict):
    version: int
    base_version: int


def http_url(v: str | None) -> str | None:
    if v is not None:
        TypeAdapter(HttpUrl).validate_python(v)
    return v


class LinkIn(Strict):
    title: str = Field(min_length=1, max_length=200)
    url: str = Field(max_length=2000)
    note: str = Field("", max_length=2000)
    _url = field_validator("url")(http_url)


class LinkPatch(Change):
    title: str | None = Field(None, min_length=1, max_length=200)
    url: str | None = Field(None, max_length=2000)
    note: str | None = Field(None, max_length=2000)
    archived: bool | None = None
    _url = field_validator("url")(http_url)


class PersonalIn(Strict):
    title: str = Field(min_length=1, max_length=200)
    notes: str = Field("", max_length=20000)
    status: Status = "todo"
    due_date: date | None = None


class PersonalPatch(Change):
    title: str | None = Field(None, min_length=1, max_length=200)
    notes: str | None = Field(None, max_length=20000)
    status: Status | None = None
    due_date: date | None = None
    archived: bool | None = None
