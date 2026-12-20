from tests.conftest import login, make_user

NEW_USER = {
    "name": "New Person",
    "email": "New.Person@Test.local",
    "password": "password123",
    "role": "Interviewer",
}


# ---------- access control: every /users route is Admin-only ----------


def test_unauthenticated_request_is_rejected(client):
    response = client.get("/api/v1/users")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_interviewer_cannot_use_any_user_endpoint(interviewer_client):
    assert interviewer_client.get("/api/v1/users").status_code == 403
    assert interviewer_client.post("/api/v1/users", json=NEW_USER).status_code == 403
    response = interviewer_client.patch("/api/v1/users/1", json={"active": False})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


# ---------- list ----------


def test_admin_can_list_users_without_password_data(admin_client):
    response = admin_client.get("/api/v1/users")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 1
    assert "admin@test.local" in [u["email"] for u in body["items"]]
    for user in body["items"]:
        assert "password" not in user
        assert "password_hash" not in user


def test_list_users_is_paginated(admin_client, db_session):
    for i in range(3):
        make_user(
            db_session,
            name=f"User {i}",
            email=f"user{i}@test.local",
            password="password123",
            role="Interviewer",
        )
    response = admin_client.get("/api/v1/users", params={"page": 1, "page_size": 2})
    body = response.json()
    assert len(body["items"]) == 2
    assert body["total"] == 4  # the admin plus the three above
    assert body["page"] == 1
    assert body["page_size"] == 2


# ---------- create ----------


def test_admin_can_create_a_user_and_email_is_lowercased(admin_client):
    response = admin_client.post("/api/v1/users", json=NEW_USER)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["email"] == "new.person@test.local"
    assert body["role"] == "Interviewer"
    assert body["active"] is True
    assert "password" not in body and "password_hash" not in body


def test_created_user_can_log_in_with_the_chosen_password(admin_client):
    admin_client.post("/api/v1/users", json=NEW_USER)
    login(admin_client, "new.person@test.local", "password123")
    me = admin_client.get("/api/v1/auth/me").json()
    assert me["role"] == "Interviewer"


def test_duplicate_email_is_a_conflict_even_with_different_case(admin_client):
    assert admin_client.post("/api/v1/users", json=NEW_USER).status_code == 201
    again = {**NEW_USER, "email": "NEW.PERSON@test.local"}
    response = admin_client.post("/api/v1/users", json=again)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


def test_create_rejects_an_unknown_role(admin_client):
    response = admin_client.post("/api/v1/users", json={**NEW_USER, "role": "Superuser"})
    assert response.status_code == 409


def test_create_rejects_a_short_password(admin_client):
    response = admin_client.post("/api/v1/users", json={**NEW_USER, "password": "short"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_create_rejects_a_malformed_email(admin_client):
    response = admin_client.post("/api/v1/users", json={**NEW_USER, "email": "not-an-email"})
    assert response.status_code == 422


def test_create_rejects_unexpected_fields(admin_client):
    response = admin_client.post("/api/v1/users", json={**NEW_USER, "active": False})
    assert response.status_code == 422


# ---------- update ----------


def test_admin_can_change_a_users_role(admin_client, db_session):
    user = make_user(
        db_session, name="Pat", email="pat@test.local", password="password123", role="Interviewer"
    )
    response = admin_client.patch(f"/api/v1/users/{user.id}", json={"role": "Admin"})
    assert response.status_code == 200
    assert response.json()["role"] == "Admin"


def test_patch_rejects_an_unknown_role(admin_client, db_session):
    user = make_user(
        db_session, name="Pat", email="pat@test.local", password="password123", role="Interviewer"
    )
    response = admin_client.patch(f"/api/v1/users/{user.id}", json={"role": "Boss"})
    assert response.status_code == 409


def test_patch_unknown_user_is_not_found(admin_client):
    response = admin_client.patch("/api/v1/users/999999", json={"name": "Ghost"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_patch_to_an_existing_email_is_a_conflict(admin_client, db_session):
    make_user(
        db_session, name="One", email="one@test.local", password="password123", role="Interviewer"
    )
    two = make_user(
        db_session, name="Two", email="two@test.local", password="password123", role="Interviewer"
    )
    response = admin_client.patch(f"/api/v1/users/{two.id}", json={"email": "one@test.local"})
    assert response.status_code == 409


def test_new_password_works_and_the_old_one_stops_working(admin_client, db_session):
    user = make_user(
        db_session, name="Pat", email="pat@test.local", password="oldpassword1", role="Interviewer"
    )
    response = admin_client.patch(f"/api/v1/users/{user.id}", json={"password": "newpassword1"})
    assert response.status_code == 200
    old = admin_client.post(
        "/api/v1/auth/login", json={"email": "pat@test.local", "password": "oldpassword1"}
    )
    assert old.status_code == 401
    login(admin_client, "pat@test.local", "newpassword1")


def test_deactivated_user_cannot_log_in(admin_client, db_session):
    user = make_user(
        db_session, name="Pat", email="pat@test.local", password="password123", role="Interviewer"
    )
    admin_client.patch(f"/api/v1/users/{user.id}", json={"active": False})
    response = admin_client.post(
        "/api/v1/auth/login", json={"email": "pat@test.local", "password": "password123"}
    )
    assert response.status_code == 401


def test_deactivating_yourself_ends_your_current_session(admin_client):
    my_id = admin_client.get("/api/v1/auth/me").json()["id"]
    response = admin_client.patch(f"/api/v1/users/{my_id}", json={"active": False})
    assert response.status_code == 200
    # Role and active are read from the database on every request.
    assert admin_client.get("/api/v1/auth/me").status_code == 401