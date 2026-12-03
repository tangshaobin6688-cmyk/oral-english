"""Application configuration loaded from environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none").strip().lower() or "none"
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1").strip().rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat").strip()

TRANSLATE_RATE_MAX = int(os.getenv("TRANSLATE_RATE_MAX", "10"))
TRANSLATE_RATE_WINDOW = int(os.getenv("TRANSLATE_RATE_WINDOW", "60"))

# Turso（libSQL 云数据库）凭据。配置后自动切换为远程库，用于无状态部署（如 HF Spaces）。
# 未配置时回退到本地 SQLite，本地开发行为不变。
TURSO_DATABASE_URL = os.getenv("TURSO_DATABASE_URL", "").strip()
TURSO_AUTH_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "").strip()
USE_TURSO = bool(TURSO_DATABASE_URL)

DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "oral_english.db"))

if USE_TURSO:
    # Remote-only 模式：sqlite+libsql://<host>?secure=true
    _url = TURSO_DATABASE_URL
    if _url.startswith("libsql://"):
        _url = "sqlite+" + _url
    elif not _url.startswith("sqlite+"):
        _url = "sqlite+libsql://" + _url
    if "?" not in _url:
        _url += "?secure=true"
    DATABASE_URL = _url
    DATABASE_CONNECT_ARGS = {"auth_token": TURSO_AUTH_TOKEN}
else:
    DATABASE_URL = f"sqlite:///{Path(DATABASE_PATH).as_posix()}"
    DATABASE_CONNECT_ARGS = {"check_same_thread": False}

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
