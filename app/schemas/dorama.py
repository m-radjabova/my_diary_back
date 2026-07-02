from pydantic import Field, field_validator

from app.models.enums import DoramaStatus
from app.schemas.common import ORMModel, TimestampedSchema


class DoramaBase(ORMModel):
    title: str = Field(min_length=1, max_length=255)
    poster_url: str | None = None
    year: int | None = Field(default=None, ge=1900, le=2100)
    description: str | None = None
    status: DoramaStatus
    rating: float | None = Field(default=None, ge=0, le=10)
    note: str | None = None
    watched_count: int = Field(default=0, ge=0)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Title bo'sh bo'lishi mumkin emas")
        return normalized

    @field_validator("description", "note")
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class DoramaCreate(DoramaBase):
    pass


class DoramaUpdate(ORMModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    poster_url: str | None = None
    year: int | None = Field(default=None, ge=1900, le=2100)
    description: str | None = None
    status: DoramaStatus | None = None
    rating: float | None = Field(default=None, ge=0, le=10)
    note: str | None = None
    watched_count: int | None = Field(default=None, ge=0)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("Title bo'sh bo'lishi mumkin emas")
        return normalized

    @field_validator("description", "note")
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class DoramaOut(TimestampedSchema, DoramaBase):
    user_id: int


class DoramaListMeta(ORMModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class DoramaListResponse(ORMModel):
    items: list[DoramaOut]
    meta: DoramaListMeta
