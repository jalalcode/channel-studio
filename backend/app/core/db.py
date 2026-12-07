from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import get_settings

_settings = get_settings()
engine = create_engine(
    _settings.database_url,
    connect_args={"check_same_thread": False} if _settings.database_url.startswith("sqlite") else {},
)


def init_db() -> None:
    from app import models  # noqa: F401  (register tables)

    SQLModel.metadata.create_all(engine)
    _add_missing_columns()


# columns added after the first release: (table, column, SQL type and default)
_NEW_COLUMNS = [
    ("video", "kind", "VARCHAR NOT NULL DEFAULT 'explainer'"),
    ("video", "format", "VARCHAR NOT NULL DEFAULT 'vertical'"),
    ("video", "mode", "VARCHAR NOT NULL DEFAULT 'motion'"),
    ("video", "animate", "BOOLEAN NOT NULL DEFAULT 0"),
    ("video", "genre", "VARCHAR NOT NULL DEFAULT 'history'"),
]


def _add_missing_columns() -> None:
    """create_all never alters an existing table, so add new columns to older databases here."""
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    with engine.begin() as conn:
        for table, column, ddl in _NEW_COLUMNS:
            if table in insp.get_table_names() and column not in {c["name"] for c in insp.get_columns(table)}:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
        if "video" in insp.get_table_names():
            # an early build kept the production mode in "kind", which now names the video template
            conn.execute(text("UPDATE video SET mode = kind, kind = 'explainer' WHERE kind IN ('motion', 'drama', 'race')"))


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
