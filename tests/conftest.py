import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

import app.models  # noqa: F401  # ensure model classes register on Base.metadata
from app.config import settings
from app.db import Base, get_db
from app.main import app as fastapi_app


def _test_database_url() -> str:
    explicit = os.environ.get("TEST_DATABASE_URL") or settings.test_database_url
    if explicit:
        return explicit
    main = settings.database_url
    if main.endswith("/job_tracker"):
        return main[: -len("/job_tracker")] + "/job_tracker_test"
    return main + "_test"


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    engine = create_engine(_test_database_url(), future=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db(test_engine: Engine) -> Iterator[Session]:
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        yield db

    fastapi_app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(fastapi_app)
    finally:
        fastapi_app.dependency_overrides.pop(get_db, None)
