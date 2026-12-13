from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session

from src.db.factory import create_database_client


@contextmanager
def database_session() -> Iterator[Session]:
    """Manage a database session for one API operation."""

    db = create_database_client()

    try:
        with db.session() as session:
            yield session

    finally:
        db.close()
