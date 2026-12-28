from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import get_db
from app.main import app
from app.models.user import User

_SCHEMA_SQL = Path(__file__).resolve().parents[2] / "database" / "schema.sql"
_NORMALIZE_SQL = _SCHEMA_SQL.parent / "umayrah" / "01_schema.sql"


def _test_db_url() -> str:
    settings = get_settings()
    if settings.test_database_url:
        return settings.test_database_url
    server_and_db, db_name = settings.database_url.rsplit("/", 1)
    return f"{server_and_db}/{db_name}_test"


def _reset_schema(engine) -> None:
    tables = (
        "feedback_points",
        "feedback_skill_ratings",
        "feedback",
        "interview_skills",
        "interview_questions",
        "interviews",
        "question_skills",
        "questions",
        "candidates",
        "users",
        "settings",
    )
    with engine.begin() as conn:
        conn.exec_driver_sql("SET FOREIGN_KEY_CHECKS=0")
        for table in tables:
            conn.exec_driver_sql(f"DROP TABLE IF EXISTS {table}")
        conn.exec_driver_sql("SET FOREIGN_KEY_CHECKS=1")
    raw = _SCHEMA_SQL.read_text(encoding="utf-8") + _NORMALIZE_SQL.read_text(encoding="utf-8")
    statements = [s.strip() for s in raw.split(";") if s.strip()]
    with engine.begin() as conn:
        for statement in statements:
            conn.exec_driver_sql(statement)


@pytest.fixture(scope="session")
def test_engine():
    url = _test_db_url()
    server_url, db_name = url.rsplit("/", 1)
    admin_engine = create_engine(server_url + "/")
    with admin_engine.begin() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {db_name}"))
    admin_engine.dispose()

    engine = create_engine(url)
    _reset_schema(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(test_engine):
    connection = test_engine.connect()
    trans = connection.begin()
    session_factory = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")
    session = session_factory()
    yield session
    session.close()
    trans.rollback()
    connection.close()


@pytest.fixture()
def client(db_session):
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def make_user(db_session, *, name: str, email: str, password: str, role: str) -> User:
    user = User(
        name=name, email=email, password_hash=hash_password(password), role=role, active=True
    )
    db_session.add(user)
    db_session.commit()
    return user


def login(client: TestClient, email: str, password: str) -> None:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text


@pytest.fixture()
def admin_client(client, db_session):
    make_user(
        db_session, name="Admin", email="admin@test.local", password="adminpass1", role="Admin"
    )
    login(client, "admin@test.local", "adminpass1")
    return client


@pytest.fixture()
def interviewer_client(client, db_session):
    make_user(
        db_session,
        name="Interviewer",
        email="interviewer@test.local",
        password="interviewpass1",
        role="Interviewer",
    )
    login(client, "interviewer@test.local", "interviewpass1")
    return client
