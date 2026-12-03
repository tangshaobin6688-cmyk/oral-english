"""Favorites CRUD endpoints scoped by anonymous device id."""
import re

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Favorite
from ..schemas import FavoriteIn, FavoriteListOut, FavoriteOut

router = APIRouter(prefix="/favorites")

DEVICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


def get_device_id(
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
) -> str:
    value = (x_device_id or "").strip() or "anonymous"
    if not DEVICE_ID_PATTERN.fullmatch(value):
        raise HTTPException(status_code=400, detail="设备标识无效")
    return value


def to_out(favorite: Favorite, duplicated: bool = False) -> FavoriteOut:
    return FavoriteOut(
        id=favorite.id,
        en=favorite.en,
        cn=favorite.cn,
        created_at=favorite.created_at,
        duplicated=duplicated,
    )


@router.get("", response_model=FavoriteListOut)
def list_favorites(
    device_id: str = Depends(get_device_id), db: Session = Depends(get_db)
):
    rows = db.scalars(
        select(Favorite)
        .where(Favorite.device_id == device_id)
        .order_by(Favorite.created_at.desc(), Favorite.id.desc())
    ).all()
    return FavoriteListOut(total=len(rows), items=[to_out(row) for row in rows])


@router.post("", response_model=FavoriteOut, status_code=201)
def create_favorite(
    payload: FavoriteIn,
    response: Response,
    device_id: str = Depends(get_device_id),
    db: Session = Depends(get_db),
):
    existing = db.scalar(
        select(Favorite).where(
            Favorite.device_id == device_id, Favorite.en == payload.en
        )
    )
    if existing:
        response.status_code = 200
        return to_out(existing, duplicated=True)

    favorite = Favorite(device_id=device_id, en=payload.en, cn=payload.cn)
    db.add(favorite)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(Favorite).where(
                Favorite.device_id == device_id, Favorite.en == payload.en
            )
        )
        if existing:
            response.status_code = 200
            return to_out(existing, duplicated=True)
        raise HTTPException(status_code=500, detail="收藏失败，请稍后重试")

    db.refresh(favorite)
    return to_out(favorite, duplicated=False)


@router.delete("/{favorite_id}", status_code=204)
def delete_favorite(
    favorite_id: int,
    device_id: str = Depends(get_device_id),
    db: Session = Depends(get_db),
):
    favorite = db.scalar(
        select(Favorite).where(
            Favorite.id == favorite_id, Favorite.device_id == device_id
        )
    )
    if not favorite:
        raise HTTPException(status_code=404, detail="收藏不存在")
    db.delete(favorite)
    db.commit()
    return None
