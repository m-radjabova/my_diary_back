from pydantic import Field, field_validator

from app.schemas.common import ORMModel, validate_app_email
from app.schemas.user import UserOut


class RegisterSchema(ORMModel):
    name: str = Field(min_length=2, max_length=120)
    email: str
    password: str = Field(min_length=6, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        normalized = " ".join(value.strip().split())
        if len(normalized) < 2:
            raise ValueError("Ism kamida 2 ta belgidan iborat bo'lishi kerak")
        return normalized

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return validate_app_email(value)


class LoginSchema(ORMModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return validate_app_email(value)


class RefreshSchema(ORMModel):
    refresh_token: str


class TokenResponse(ORMModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    user: UserOut
