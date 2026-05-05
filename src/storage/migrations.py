"""Database initialization and migration utilities."""
import logging
from pathlib import Path
from typing import Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.storage.database import Base
from src.config import get_settings

logger = logging.getLogger(__name__)


def get_database_path(database_url: str) -> Optional[Path]:
    """Extract file path from SQLite database URL."""
    if database_url.startswith("sqlite:///"):
        path = database_url.replace("sqlite:///", "")
        if path.startswith("./"):
            path = path[2:]
        return Path(path)
    return None


def init_database(database_url: Optional[str] = None, drop_existing: bool = False) -> Engine:
    """Initialize the database with all tables.

    Args:
        database_url: Optional database URL override
        drop_existing: If True, drop existing tables before creating

    Returns:
        SQLAlchemy Engine instance
    """
    settings = get_settings()
    db_url = database_url or settings.database_url

    engine = create_engine(
        db_url,
        connect_args={"check_same_thread": False} if "sqlite" in db_url else {},
    )

    if drop_existing:
        logger.warning("Dropping all existing tables...")
        Base.metadata.drop_all(engine)

    logger.info("Creating database tables...")
    Base.metadata.create_all(engine)

    db_path = get_database_path(db_url)
    if db_path:
        logger.info(f"Database initialized at: {db_path.absolute()}")
    else:
        logger.info(f"Database initialized: {db_url}")

    return engine


def check_database_exists(database_url: Optional[str] = None) -> bool:
    """Check if the database file exists and has tables."""
    settings = get_settings()
    db_url = database_url or settings.database_url

    db_path = get_database_path(db_url)
    if db_path is None:
        return True  # Non-file databases are considered existing

    if not db_path.exists():
        return False

    # Check if tables exist
    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM sqlite_master WHERE type='table'"))
            count = result.scalar()
            return count > 0
    except Exception:
        return False
    finally:
        engine.dispose()


def get_table_names(database_url: Optional[str] = None) -> list[str]:
    """Get list of table names in the database."""
    settings = get_settings()
    db_url = database_url or settings.database_url

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"))
            return [row[0] for row in result]
    finally:
        engine.dispose()


def vacuum_database(database_url: Optional[str] = None) -> None:
    """Run VACUUM on the database to reclaim space after deletions."""
    settings = get_settings()
    db_url = database_url or settings.database_url

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            conn.execute(text("VACUUM"))
            logger.info("Database vacuumed successfully")
    finally:
        engine.dispose()
