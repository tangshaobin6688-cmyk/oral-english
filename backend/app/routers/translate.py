"""AI expression generation endpoint."""
import asyncio
from collections import deque
from time import monotonic

from fastapi import APIRouter, HTTPException, Request

from ..config import TRANSLATE_RATE_MAX, TRANSLATE_RATE_WINDOW
from ..schemas import TranslateIn, TranslateOut
from ..services.llm import LLMError, generate_expression

router = APIRouter()

_buckets: dict[str, deque[float]] = {}
_lock = asyncio.Lock()


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip() or "unknown"
    return request.client.host if request.client else "unknown"


async def _enforce_rate_limit(request: Request) -> None:
    now = monotonic()
    key = _client_key(request)
    async with _lock:
        bucket = _buckets.setdefault(key, deque())
        while bucket and now - bucket[0] >= TRANSLATE_RATE_WINDOW:
            bucket.popleft()
        if len(bucket) >= TRANSLATE_RATE_MAX:
            raise HTTPException(status_code=429, detail="请求过于频繁，请稍后再试")
        bucket.append(now)

        if len(_buckets) > 1000:
            stale = [
                item
                for item, hits in _buckets.items()
                if not hits or now - hits[-1] >= TRANSLATE_RATE_WINDOW
            ]
            for item in stale:
                _buckets.pop(item, None)


@router.post("/translate", response_model=TranslateOut)
async def translate(payload: TranslateIn, request: Request):
    await _enforce_rate_limit(request)
    try:
        result = await generate_expression(payload.text, payload.tone, payload.level)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc) or "生成失败，请稍后重试") from None
    return TranslateOut(**result)
