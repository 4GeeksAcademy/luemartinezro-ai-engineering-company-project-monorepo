"""
Inventory database — SQLModel engine & session dependency.

Connects to Supabase PostgreSQL via the DATABASE_URL setting.
TinyDB (users/auth) remains untouched.
"""

from collections.abc import Generator
from sqlmodel import Session, SQLModel, create_engine

from app.core.settings import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a SQLModel session per request."""
    with Session(engine) as session:
        yield session


def create_all_tables() -> None:
    """Create all SQLModel tables in Supabase."""
    SQLModel.metadata.create_all(engine)