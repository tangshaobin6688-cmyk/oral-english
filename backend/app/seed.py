"""Idempotent seed loader for bundled sentences."""
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Sentence

SEED_FILE = Path(__file__).resolve().parent / "data" / "sentences_seed.json"


def seed_sentences(db: Session) -> int:
    """Import seed sentences that do not exist yet. Returns inserted count."""
    if not SEED_FILE.exists():
        return 0

    with SEED_FILE.open("r", encoding="utf-8") as fh:
        rows = json.load(fh)

    inserted = 0
    for row in rows:
        exists = db.scalar(
            select(Sentence.id).where(
                Sentence.source == row["source"],
                Sentence.en == row["en"],
            )
        )
        if exists:
            continue
        db.add(
            Sentence(
                category=row["category"],
                en=row["en"],
                cn=row["cn"],
                phonetic=row.get("phonetic", ""),
                tip=row.get("tip", ""),
                source=row["source"],
            )
        )
        inserted += 1

    if inserted:
        db.commit()
    return inserted
