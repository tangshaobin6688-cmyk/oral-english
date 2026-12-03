"""FastAPI entry point."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import ALLOWED_ORIGINS
from .db import Base, SessionLocal, engine, ensure_schema
from .routers import favorites, sentences, translate, tts
from .seed import seed_sentences
from .services.llm import llm_mode


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_schema()
    with SessionLocal() as db:
        seed_sentences(db)
    yield


app = FastAPI(title="英文口语快速精通 API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "llm": llm_mode()}


app.include_router(sentences.router, prefix="/api", tags=["sentences"])
app.include_router(favorites.router, prefix="/api", tags=["favorites"])
app.include_router(translate.router, prefix="/api", tags=["translate"])
app.include_router(tts.router, prefix="/api", tags=["tts"])

# 生产环境可选：由 FastAPI 直接托管前端构建产物（同域，无 CORS 问题）
DIST_DIR = Path(
    os.getenv("FRONTEND_DIST", str(Path(__file__).resolve().parents[2] / "frontend" / "dist"))
)
if DIST_DIR.is_dir():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = DIST_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")
