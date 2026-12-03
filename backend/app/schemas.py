"""Pydantic request/response schemas."""
from typing import List, Literal

from pydantic import BaseModel, Field, field_validator


class SentenceOut(BaseModel):
    id: int
    category: str
    en: str
    cn: str
    phonetic: str = ""
    tip: str = ""
    source: str
    tag: str


class DailyOut(BaseModel):
    date: str
    sentences: List[SentenceOut]


class CategoryOut(BaseModel):
    key: str
    name: str
    icon: str
    tag: str
    count: int


class SentenceListOut(BaseModel):
    total: int
    items: List[SentenceOut]


class FavoriteIn(BaseModel):
    en: str = Field(min_length=1, max_length=300)
    cn: str = Field(default="", max_length=500)

    @field_validator("en", "cn", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class FavoriteOut(BaseModel):
    id: int
    en: str
    cn: str
    created_at: str
    duplicated: bool = False


class FavoriteListOut(BaseModel):
    total: int
    items: List[FavoriteOut]


class TranslateIn(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    tone: Literal["polite", "casual", "business", "slang"] = "polite"
    level: Literal["general", "easy", "advanced"] = "general"

    @field_validator("text", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class TranslateMain(BaseModel):
    en: str
    cn: str
    phonetic: str = ""
    tip: str = ""


class TranslateAlternative(BaseModel):
    en: str
    cn: str = ""


class TranslatePayload(BaseModel):
    main: TranslateMain
    alternatives: List[TranslateAlternative] = Field(default_factory=list)


class TranslateOut(TranslatePayload):
    mock: bool = False
