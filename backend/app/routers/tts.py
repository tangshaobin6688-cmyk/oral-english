"""Reserved TTS endpoint placeholder."""
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()


@router.get("/tts")
def text_to_speech(text: str = Query(default="")):
    raise HTTPException(
        status_code=501,
        detail="TTS service not implemented; use browser speechSynthesis",
    )
