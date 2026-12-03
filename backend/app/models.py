"""ORM models for sentences and favorites."""
from datetime import datetime

from sqlalchemy import Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Sentence(Base):
    __tablename__ = "sentences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    en: Mapped[str] = mapped_column(Text, nullable=False)
    cn: Mapped[str] = mapped_column(Text, nullable=False)
    phonetic: Mapped[str] = mapped_column(Text, default="")
    tip: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="category")
    created_at: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )

    __table_args__ = (
        Index("idx_sentences_category", "category"),
        Index("idx_sentences_source", "source"),
    )


class Favorite(Base):
    __tablename__ = "favorites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(64), nullable=False, default="", index=True)
    en: Mapped[str] = mapped_column(Text, nullable=False)
    cn: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )

    __table_args__ = (
        Index("uq_favorites_device_en", "device_id", "en", unique=True),
    )
