from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.enums import DoramaStatus
from app.models.user import User
from app.schemas.dorama import DoramaCreate, DoramaListResponse, DoramaOut, DoramaUpdate
from app.services.dorama_service import DoramaService

router = APIRouter(prefix="/doramas", tags=["Doramas"])


@router.get("/", response_model=DoramaListResponse)
def list_my_doramas(
    search: str | None = Query(default=None, min_length=1, max_length=255),
    status_filter: DoramaStatus | None = Query(default=None, alias="status"),
    sort: str = Query(default="recent", pattern="^(recent|rating|rewatch|title)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=6, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total_items = DoramaService(db).list_for_user(
        current_user,
        search=search,
        status=status_filter,
        sort=sort,
        page=page,
        page_size=page_size,
    )
    total_pages = max(1, (total_items + page_size - 1) // page_size)
    return {
        "items": items,
        "meta": {
            "page": page,
            "page_size": page_size,
            "total_items": total_items,
            "total_pages": total_pages,
        },
    }


@router.post("/", response_model=DoramaOut, status_code=status.HTTP_201_CREATED)
def create_dorama(
    payload: DoramaCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return DoramaService(db).create(current_user, payload)


@router.get("/{dorama_id}", response_model=DoramaOut)
def get_dorama(
    dorama_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return DoramaService(db).get_for_user(current_user, dorama_id)


@router.patch("/{dorama_id}", response_model=DoramaOut)
def update_dorama(
    dorama_id: int,
    payload: DoramaUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return DoramaService(db).update(current_user, dorama_id, payload)


@router.delete("/{dorama_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dorama(
    dorama_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    DoramaService(db).delete(current_user, dorama_id)


@router.post("/{dorama_id}/poster", response_model=DoramaOut)
def upload_dorama_poster(
    dorama_id: int,
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return DoramaService(db).update_poster(current_user, dorama_id, image)


@router.delete("/{dorama_id}/poster", response_model=DoramaOut)
def delete_dorama_poster(
    dorama_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return DoramaService(db).delete_poster(current_user, dorama_id)
