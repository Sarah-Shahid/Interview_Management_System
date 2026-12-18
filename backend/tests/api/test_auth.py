from tests.conftest import login, make_user


def test_login_succeeds_with_correct_credentials(client, db_session):
    make_user(
        db_session, name="A", email="a@test.local", password="password1", role="Interviewer"
    )
    response = client.post(
        "/api/v1/auth/login", json={"email": "a@test.local", "password": "password1"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == "a@test.local"


def test_login_fails_with_wrong_password(client, db_session):
    make_user(
        db_session, name="A", email="a@test.local", password="password1", role="Interviewer"
    )
    response = client.post(
        "/api/v1/auth/login", json={"email": "a@test.local", "password": "wrong"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_fails_for_deactivated_user(client, db_session):
    user = make_user(
        db_session, name="A", email="a@test.local", password="password1", role="Interviewer"
    )
    user.active = False
    db_session.commit()
    response = client.post(
        "/api/v1/auth/login", json={"email": "a@test.local", "password": "password1"}
    )
    assert response.status_code == 401


def test_me_requires_authentication(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_me_returns_current_user_after_login(client, db_session):
    make_user(db_session, name="A", email="a@test.local", password="password1", role="Admin")
    login(client, "a@test.local", "password1")
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert response.json()["role"] == "Admin"


def test_logout_clears_the_session(client, db_session):
    make_user(db_session, name="A", email="a@test.local", password="password1", role="Admin")
    login(client, "a@test.local", "password1")
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401
