"""SQLite / Turso(libSQL) engine, session factory and declarative base."""
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATABASE_CONNECT_ARGS, DATABASE_URL, USE_TURSO

engine = create_engine(
    DATABASE_URL,
    connect_args=DATABASE_CONNECT_ARGS,
    future=True,
)


if not USE_TURSO:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    pass


def ensure_schema():
    """Apply lightweight migrations for databases created by older versions."""
    if USE_TURSO:
        # Turso 是全新库，create_all 已建立正确表结构，无需迁移。
        return
    inspector = inspect(engine)
    if "favorites" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("favorites")}
    with engine.begin() as connection:
        if "device_id" not in columns:
            connection.execute(
                text(
                    "ALTER TABLE favorites "
                    "ADD COLUMN device_id VARCHAR(64) NOT NULL DEFAULT ''"
                )
            )
        connection.execute(text("DROP INDEX IF EXISTS uq_favorites_en"))
        connection.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_favorites_device_en "
                "ON favorites (device_id, en)"
            )
        )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
