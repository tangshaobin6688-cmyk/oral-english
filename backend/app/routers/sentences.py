"""Sentence, category and daily-sentence endpoints."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..constants import CATEGORIES, CATEGORY_KEYS, DAILY_CATEGORIES, category_tag
from ..db import get_db
from ..models import Sentence
from ..schemas import CategoryOut, DailyOut, SentenceListOut, SentenceOut

router = APIRouter()

DAILY_EPOCH = date(2026, 1, 1)
VALID_SOURCES = {"daily", "category", "ai"}


def to_out(sentence: Sentence) -> SentenceOut:
    return SentenceOut(
        id=sentence.id,
        category=sentence.category,
        en=sentence.en,
        cn=sentence.cn,
        phonetic=sentence.phonetic or "",
        tip=sentence.tip or "",
        source=sentence.source,
        tag=category_tag(sentence.category),
    )


@router.get("/daily", response_model=DailyOut)
def get_daily(db: Session = Depends(get_db)):
    today = date.today()
    day_index = (today - DAILY_EPOCH).days
    sentences = []
    for category in DAILY_CATEGORIES:
        rows = db.scalars(
            select(Sentence)
            .where(Sentence.source == "daily", Sentence.category == category)
            .order_by(Sentence.id)
        ).all()
        if rows:
            sentences.append(rows[day_index % len(rows)])
    return DailyOut(date=today.isoformat(), sentences=[to_out(row) for row in sentences])


@router.get("/categories", response_model=list[CategoryOut])
def get_categories(db: Session = Depends(get_db)):
    rows = db.execute(
        select(Sentence.category, func.count(Sentence.id))
        .where(Sentence.source == "category")
        .group_by(Sentence.category)
    ).all()
    counts = dict(rows)
    return [
        CategoryOut(
            key=item["key"],
            name=item["name"],
            icon=item["icon"],
            tag=item["tag"],
            count=counts.get(item["key"], 0),
        )
        for item in CATEGORIES
    ]


@router.get("/sentences", response_model=SentenceListOut)
def get_sentences(
    category: str | None = Query(default=None),
    source: str = Query(default="category"),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    if category and category not in CATEGORY_KEYS:
        raise HTTPException(status_code=400, detail="未知的场景分类")
    if source not in VALID_SOURCES:
        raise HTTPException(status_code=400, detail="未知的句子来源")

    stmt = select(Sentence).where(Sentence.source == source)
    count_stmt = select(func.count(Sentence.id)).where(Sentence.source == source)
    if category:
        stmt = stmt.where(Sentence.category == category)
        count_stmt = count_stmt.where(Sentence.category == category)

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(Sentence.id).limit(limit)).all()
    return SentenceListOut(total=total, items=[to_out(row) for row in rows])
