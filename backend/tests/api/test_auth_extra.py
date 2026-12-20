from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings
from app.core.constants import COOKIE_NAME
from app.core.security import create_access_token
from tests.conftest import login, make_user


def _user(db_session):
    return make_user(
        db_session, name="A", email="a@test.local", password="password1", role="Interviewer"
    )


def test_login_sets_an_httponly_samesite_strict_session_cookie(client, db_session):
    _user(db_session)
    response = client.post(
        "/api/v1/auth/login", json={"email": "a@test.local", "password": "password1"}
    )
    cookie = response.headers["set-cookie"].lower()
    assert f"{COOKIE_NAME}=" in cookie
    assert "httponly" in cookie
    assert "samesite=strict" in cookie


def test_login_response_never_contains_password_data(client, db_session):
    _user(db_session)
    body = client.post(
        "/api/v1/auth/login", json={"email": "a@test.local", "password": "password1"}
    ).json()
    assert "password" not in body and "password_hash" not in body


def test_unknown_email_and_wrong_password_give_the_same_error(client, db_session):
    _user(db_session)
    wrong_password = client.post(
        "/api/v1/auth/login", json={"email": "a@test.local", "password": "nope-nope"}
    )
    unknown_email = client.post(
        "/api/v1/auth/login", json={"email": "ghost@test.local", "password": "password1"}
    )
    assert unknown_email.status_code == 401
    assert unknown_email.json()["error"]["code"] == "INVALID_CREDENTIALS"
    # Same message either way, so the API does not reveal which emails exist.
    assert unknown_email.json()["error"] == wrong_password.json()["error"]


def test_login_requires_both_fields(client):
    assert client.post("/api/v1/auth/login", json={"email": "a@test.local"}).status_code == 422
    assert client.post("/api/v1/auth/login", json={"password": "password1"}).status_code == 422


def test_every_authenticated_request_reissues_the_cookie(client, db_session):
    _user(db_session)
    login(client, "a@test.local", "password1")
    response = client.get("/api/v1/auth/me")
    assert f"{COOKIE_NAME}=" in response.headers.get("set-cookie", "")


def test_me_includes_the_ai_enabled_flag(client, db_session):
    _user(db_session)
    login(client, "a@test.local", "password1")
    body = client.get("/api/v1/auth/me").json()
    assert isinstance(body["ai_enabled"], bool)
    assert body["email"] == "a@test.local"


def test_garbage_cookie_is_rejected(client):
    client.cookies.set(COOKIE_NAME, "not-a-real-token")
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_expired_token_is_rejected(client, db_session):
    user = _user(db_session)
    expired = jwt.encode(
        {"sub": str(user.id), "exp": datetime.now(UTC) - timedelta(minutes=1)},
        get_settings().jwt_secret,
        algorithm="HS256",
    )
    client.cookies.set(COOKIE_NAME, expired)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_token_signed_with_the_wrong_secret_is_rejected(client, db_session):
    user = _user(db_session)
    forged = jwt.encode(
        {"sub": str(user.id), "exp": datetime.now(UTC) + timedelta(minutes=5)},
        "some-other-secret-that-is-long-enough-for-hs256",
        algorithm="HS256",
    )
    client.cookies.set(COOKIE_NAME, forged)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_valid_token_for_a_user_that_does_not_exist_is_rejected(client):
    client.cookies.set(COOKIE_NAME, create_access_token(999999))
    assert client.get("/api/v1/auth/me").status_code == 401


def test_deactivating_a_user_invalidates_their_existing_session(client, db_session):
    user = _user(db_session)
    login(client, "a@test.local", "password1")
    user.active = False
    db_session.commit()
    assert client.get("/api/v1/auth/me").status_code == 401


def test_logout_without_a_session_still_succeeds(client):
    assert client.post("/api/v1/auth/logout").status_code == 204