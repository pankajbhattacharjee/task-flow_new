import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EmailValue = Annotated[str, Field(min_length=3, max_length=254)]
PasswordValue = Annotated[str, Field(min_length=8, max_length=72)]
LoginPasswordValue = Annotated[str, Field(min_length=8, max_length=128)]
UsernameValue = Annotated[str, Field(min_length=3, max_length=32)]


class RegisterInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    username: UsernameValue | None = None
    email: EmailValue
    password: PasswordValue

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("Enter a valid email address.")
        return normalized

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"[A-Za-z0-9_.-]+", value):
            raise ValueError("Username can contain letters, numbers, dots, underscores, and hyphens.")
        return value.lower() if value is not None else None

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes.")
        return value


class LoginInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    username: str | None = Field(default=None, min_length=1, max_length=254)
    email: str | None = Field(default=None, min_length=3, max_length=254)
    password: LoginPasswordValue

    @model_validator(mode="after")
    def require_login_identifier(self):
        if not self.username and not self.email:
            raise ValueError("Enter a username or email address.")
        return self


class UserRead(BaseModel):
    id: str
    first_name: str
    last_name: str
    username: str
    email: str
    created_at: str
