from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.jwt import create_token, decode_token
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginSchema, RegisterSchema
from app.services.base import BaseService, ServiceError


class AuthService(BaseService):
    def register(self, payload: RegisterSchema) -> dict:
        normalized_email = payload.email.strip().lower()
        existing_user = self.db.execute(
            select(User).where(func.lower(User.email) == normalized_email)
        ).scalar_one_or_none()
        if existing_user:
            raise self.bad_request("Bu email allaqachon mavjud")

        user = User(
            name=payload.name,
            email=normalized_email,
            password_hash=hash_password(payload.password),
        )
        self.db.add(user)
        self.commit()
        self.refresh(user)
        return self._issue_tokens(user)

    def login(self, payload: LoginSchema) -> dict:
        normalized_email = payload.email.strip().lower()
        user = self.db.execute(
            select(User).where(func.lower(User.email) == normalized_email)
        ).scalar_one_or_none()
        if not user or not verify_password(payload.password, user.password_hash):
            raise ServiceError(401, "Invalid credentials")

        return self._issue_tokens(user)

    def refresh_access_token(self, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise ServiceError(401, "Invalid refresh token")

        user_id = payload.get("sub")
        if user_id is None:
            raise ServiceError(401, "Invalid refresh token payload")

        try:
            resolved_user_id = int(user_id)
        except (TypeError, ValueError) as exc:
            raise ServiceError(401, "Invalid refresh token payload") from exc

        user = self.db.get(User, resolved_user_id)
        if not user or not user.refresh_token_hash:
            raise ServiceError(401, "Refresh token expired")
        if not verify_password(refresh_token, user.refresh_token_hash):
            raise ServiceError(401, "Refresh token mismatch")

        access_token = create_token(
            payload={"sub": str(user.id), "type": "access"},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": user,
        }

    def logout(self, user: User) -> None:
        user.refresh_token_hash = None
        self.db.add(user)
        self.commit()

    def _issue_tokens(self, user: User) -> dict:
        access_token = create_token(
            payload={"sub": str(user.id), "type": "access"},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
        refresh_token = create_token(
            payload={"sub": str(user.id), "type": "refresh"},
            expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        user.refresh_token_hash = hash_password(refresh_token)
        self.db.add(user)
        self.commit()
        self.refresh(user)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": user,
        }


def get_auth_service(db: Session) -> AuthService:
    return AuthService(db)
