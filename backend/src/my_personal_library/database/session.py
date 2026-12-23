import logging
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from my_personal_library.config import settings

logger = logging.getLogger(__name__)

engine = create_engine(
    settings.database_url.get_secret_value(),
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    expire_on_commit=False,  # often helpful if you inspect objects after commit
)


class Base(DeclarativeBase):
    pass

def get_db() -> Generator[Session,None,None]:
    """
    Provides a DB session to a Fast api EP
    The session is always closed after the request
    Transactions are rolled back if an exception occurs
    """
    db = SessionLocal()
    try:
        yield db
    except:
        db.rollback()
    finally:
        db.close()

def check_database_connection() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.exception("Database connectivity check failed")
        return False