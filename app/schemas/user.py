from pydantic import Field, field_validator

from app.schemas.common import ORMModel, TimestampedSchema, validate_app_email


class UserBase(ORMModel):
    name: str = Field(min_length=2, max_length=120)
    email: str
    avatar_url: str | None = None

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


class UserUpdate(ORMModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = " ".join(value.strip().split())
        if len(normalized) < 2:
            raise ValueError("Ism kamida 2 ta belgidan iborat bo'lishi kerak")
        return normalized

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_app_email(value)


class PasswordChangeSchema(ORMModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


class UserOut(TimestampedSchema, UserBase):
    pass
