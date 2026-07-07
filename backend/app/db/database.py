from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, create_engine, event

from backend.app.core.config import Settings, get_settings


def build_sqlite_url(db_path: Path) -> str:
    return f"sqlite:///{db_path}"


def create_sqlite_engine(settings: Settings | None = None) -> Engine:
    app_settings = settings or get_settings()
    app_settings.sqlite_db_path.parent.mkdir(parents=True, exist_ok=True)

    engine = create_engine(
        build_sqlite_url(app_settings.sqlite_db_path),
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, connection_record) -> None:
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    return engine


engine = create_sqlite_engine()
