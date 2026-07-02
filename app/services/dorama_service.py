from fastapi import UploadFile
from sqlalchemy import func, or_, select

from app.models.dorama import Dorama
from app.models.enums import DoramaStatus
from app.models.user import User
from app.schemas.dorama import DoramaCreate, DoramaUpdate
from app.services.base import BaseService
from app.services.user_service import UserService


class DoramaService(BaseService):
    def list_for_user(
        self,
        user: User,
        *,
        search: str | None = None,
        status: DoramaStatus | None = None,
        sort: str = "recent",
        page: int = 1,
        page_size: int = 6,
    ) -> tuple[list[Dorama], int]:
        filters = [Dorama.user_id == user.id]

        if status is not None:
            filters.append(Dorama.status == status)

        if search:
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Dorama.title.ilike(pattern),
                    Dorama.description.ilike(pattern),
                    Dorama.note.ilike(pattern),
                )
            )

        total_items = self.db.execute(select(func.count()).select_from(Dorama).where(*filters)).scalar_one()

        statement = select(Dorama).where(*filters)
        if sort == "rating":
            statement = statement.order_by(Dorama.rating.desc().nullslast(), Dorama.id.asc())
        elif sort == "rewatch":
            statement = statement.order_by(Dorama.watched_count.desc(), Dorama.id.asc())
        elif sort == "title":
            statement = statement.order_by(Dorama.title.asc(), Dorama.id.asc())
        else:
            statement = statement.order_by(Dorama.id.desc())

        statement = statement.offset((page - 1) * page_size).limit(page_size)
        return list(self.db.execute(statement).scalars().all()), total_items

    def get_for_user(self, user: User, dorama_id: int) -> Dorama:
        dorama = self.db.get(Dorama, dorama_id)
        if not dorama or dorama.user_id != user.id:
            raise self.not_found("Dorama")
        return dorama

    def create(self, user: User, payload: DoramaCreate) -> Dorama:
        dorama = Dorama(user_id=user.id, **payload.model_dump())
        self.db.add(dorama)
        self.commit()
        return self.refresh(dorama)

    def update(self, user: User, dorama_id: int, payload: DoramaUpdate) -> Dorama:
        dorama = self.get_for_user(user, dorama_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(dorama, field, value)
        self.db.add(dorama)
        self.commit()
        return self.refresh(dorama)

    def delete(self, user: User, dorama_id: int) -> None:
        dorama = self.get_for_user(user, dorama_id)
        self.db.delete(dorama)
        self.commit()

    def update_poster(self, user: User, dorama_id: int, image: UploadFile) -> Dorama:
        dorama = self.get_for_user(user, dorama_id)
        dorama.poster_url = UserService(self.db)._upload_image(
            image,
            folder="/my-dorama-diary/posters",
            width=900,
            quality=82,
        )
        self.db.add(dorama)
        self.commit()
        return self.refresh(dorama)

    def delete_poster(self, user: User, dorama_id: int) -> Dorama:
        dorama = self.get_for_user(user, dorama_id)
        dorama.poster_url = None
        self.db.add(dorama)
        self.commit()
        return self.refresh(dorama)
