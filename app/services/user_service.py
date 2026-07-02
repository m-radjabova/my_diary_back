from __future__ import annotations

import uuid
from pathlib import Path

import requests
from fastapi import UploadFile, status
from sqlalchemy import func, select

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.user import PasswordChangeSchema, UserUpdate
from app.services.base import BaseService, ServiceError
from app.utils.imagekit import build_imagekit_webp_url


class UserService(BaseService):
    def update_current_user(self, current_user: User, payload: UserUpdate) -> User:
        data = payload.model_dump(exclude_unset=True)
        if "name" in data and data["name"] is not None:
            data["name"] = " ".join(data["name"].strip().split())
        if "email" in data and data["email"] is not None:
            data["email"] = data["email"].strip().lower()
            self._ensure_email_available(data["email"], exclude_user_id=current_user.id)

        for field, value in data.items():
            setattr(current_user, field, value)

        self.db.add(current_user)
        self.commit()
        return self.refresh(current_user)

    def change_my_password(self, current_user: User, payload: PasswordChangeSchema) -> User:
        if not verify_password(payload.current_password, current_user.password_hash):
            raise self.bad_request("Joriy parol noto'g'ri")

        current_user.password_hash = hash_password(payload.new_password)
        current_user.refresh_token_hash = None
        self.db.add(current_user)
        self.commit()
        return self.refresh(current_user)

    def update_avatar(self, user: User, image: UploadFile) -> User:
        uploaded_url = self._upload_image(
            image,
            folder="/my-dorama-diary/avatars",
            width=512,
            quality=82,
        )
        user.avatar_url = uploaded_url
        self.db.add(user)
        self.commit()
        return self.refresh(user)

    def delete_avatar(self, user: User) -> User:
        user.avatar_url = None
        self.db.add(user)
        self.commit()
        return self.refresh(user)

    def _ensure_email_available(self, email: str, exclude_user_id: int | None = None) -> None:
        existing_user = self.db.execute(
            select(User).where(func.lower(User.email) == email.lower())
        ).scalar_one_or_none()
        if existing_user and existing_user.id != exclude_user_id:
            raise self.bad_request("Bu email allaqachon mavjud")

    @staticmethod
    def _resolve_extension(filename: str, content_type: str) -> str:
        extension = Path(filename).suffix.lower().lstrip(".")
        if extension in {"jpg", "jpeg", "png", "webp"}:
            return "jpg" if extension == "jpeg" else extension

        content_map = {
            "image/jpeg": "jpg",
            "image/png": "png",
            "image/webp": "webp",
        }
        return content_map.get(content_type, "jpg")

    def _upload_image(self, image: UploadFile, *, folder: str, width: int, quality: int = 80) -> str:
        if not image.content_type or not image.content_type.startswith("image/"):
            raise ServiceError(status.HTTP_400_BAD_REQUEST, "Faqat rasm yuklash mumkin")

        file_extension = self._resolve_extension(image.filename or "", image.content_type)
        filename = f"{uuid.uuid4().hex}.{file_extension}"
        image.file.seek(0)
        file_bytes = image.file.read()

        original_url = self._upload_to_imagekit(filename, file_bytes, folder=folder)
        return build_imagekit_webp_url(original_url, width=width, quality=quality) or original_url

    @staticmethod
    def _upload_to_imagekit(filename: str, file_bytes: bytes, *, folder: str) -> str:
        if not settings.IMAGEKIT_PRIVATE_KEY or not settings.IMAGEKIT_URL_ENDPOINT:
            raise ServiceError(status.HTTP_500_INTERNAL_SERVER_ERROR, "ImageKit sozlanmagan")

        response = requests.post(
            "https://upload.imagekit.io/api/v1/files/upload",
            auth=(settings.IMAGEKIT_PRIVATE_KEY, ""),
            files={"file": (filename, file_bytes)},
            data={
                "fileName": filename,
                "folder": folder,
                "useUniqueFileName": "true",
            },
            timeout=30,
        )

        if response.status_code >= 400:
            raise ServiceError(status.HTTP_502_BAD_GATEWAY, "ImageKit upload xatosi")

        uploaded_url = response.json().get("url")
        if not uploaded_url:
            raise ServiceError(status.HTTP_502_BAD_GATEWAY, "ImageKit javobida url topilmadi")
        return uploaded_url
