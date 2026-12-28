import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from my_personal_library.database.session import Base
from my_personal_library.models import Document, DocumentChunk


@pytest.fixture(scope="session")
def test_engine():
    database_url = os.getenv("TEST_DATABASE_URL")

    if not database_url:
        pytest.fail("TEST_DATABASE_URL environment variable is required.")

    # Safety check: never run these tests against the application database.
    database_name = make_url(database_url).database

    if database_name != "personal_library_test":
        pytest.fail(
            "Tests must run against personal_library_test, "
            f"not {database_name}."
        )

    engine = create_engine(database_url)

    # Create tables in the dedicated test database.
    Base.metadata.create_all(bind=engine)

    yield engine

    # Remove test tables after the test session.
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    TestSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    db = TestSessionLocal()

    try:
        yield db
    finally:
        db.rollback()
        db.close()