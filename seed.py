from __future__ import annotations

from dotenv import load_dotenv

load_dotenv(override=True)

from sqlalchemy import delete, select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.dorama import Dorama
from app.models.enums import DoramaStatus
from app.models.user import User


SEEDED_USER = {
    "name": "Muslima",
    "email": "muslima@gmail.com",
    "password": "12345678",
}

DORAMAS = [
    {"title": "Игра в кальмара", "watched_count": 1},
    {"title": "Мы все мертвы", "watched_count": 1},
    {"title": "Брендинг в Сонсу-доне", "watched_count": 1},
    {"title": "Поезд в Пусан", "watched_count": 1, "note": "Фильм"},
    {"title": "Обязанности после школы", "watched_count": 2},
    {"title": "Месть от третьего лица", "watched_count": 1},
    {"title": "Счастье", "watched_count": 2},
    {"title": "Криминальный город 2", "watched_count": 1, "note": "Фильм"},
    {"title": "Корабль в Пусан", "watched_count": 1, "note": "Фильм"},
    {"title": "Хваран", "watched_count": 3},
    {"title": "Soundtrack #1", "watched_count": 1},
    {"title": "Наступает ночь", "watched_count": 1},
    {"title": "Божественная ярость", "watched_count": 1, "note": "Фильм"},
    {"title": "Доктор в кризисе", "watched_count": 3},
    {"title": "Существо из Кёнсона", "watched_count": 1},
    {"title": "Что случилось с секретарём Ким?", "watched_count": 2},
]


def upsert_user(db) -> User:
    normalized_email = SEEDED_USER["email"].strip().lower()
    user = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()

    if user is None:
        user = User(
            name=SEEDED_USER["name"],
            email=normalized_email,
            password_hash=hash_password(SEEDED_USER["password"]),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"User yaratildi: {normalized_email}")
        return user

    user.name = SEEDED_USER["name"]
    user.email = normalized_email
    user.password_hash = hash_password(SEEDED_USER["password"])
    user.refresh_token_hash = None
    db.add(user)
    db.commit()
    db.refresh(user)
    print(f"User yangilandi: {normalized_email}")
    return user


def reseed_user_doramas(db, user: User) -> None:
    db.execute(delete(Dorama).where(Dorama.user_id == user.id))
    db.commit()

    for item in DORAMAS:
        db.add(
            Dorama(
                user_id=user.id,
                title=item["title"],
                poster_url=None,
                year=None,
                description=None,
                status=DoramaStatus.COMPLETED,
                rating=None,
                note=item.get("note"),
                watched_count=item["watched_count"],
            )
        )

    db.commit()
    print(f"{len(DORAMAS)} ta dorama userga bog'landi")


def main() -> None:
    db = SessionLocal()
    try:
        user = upsert_user(db)
        reseed_user_doramas(db, user)
    finally:
        db.close()


if __name__ == "__main__":
    main()
