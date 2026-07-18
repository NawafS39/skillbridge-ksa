"""SQLite engine/session helpers for the SkillBridge database."""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from .config import DB_PATH
from .models import Base


def get_engine(path: str | Path | None = None) -> Engine:
    """Create a SQLite engine at ``path`` (defaults to config.DB_PATH)."""
    resolved = Path(path) if path is not None else DB_PATH
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{resolved}")


def init_db(engine: Engine) -> None:
    """Rebuild-from-scratch: drop all known tables then recreate them."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


@contextmanager
def session_scope(engine: Engine) -> Iterator[Session]:
    """Provide a transactional session scope bound to ``engine``."""
    session_factory = sessionmaker(bind=engine)
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
