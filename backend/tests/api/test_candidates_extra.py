import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from tests.conftest import login, make_user

CANDIDATE = {"name": "Jane Doe", "yoe": 3, "notes": "Strong fundamentals.", "resume_text": "CV"}


@pytest.fixture()
def new_client(db_session):
    """Factory for extra, independent logged-out clients that share the test DB session."""

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    def _make() -> TestClient:
        return TestClient(app)

    yield _make
    app.dependency_overrides.clear()


def _interview_for(owner_client, candidate_id):
    response = owner_client.post(
        "/api/v1/interviews",
        json={
            "candidate_id": candidate_id,
            "role": "Backend Engineer",
            "tech_stacks": ["Python"],
            "length_minutes": 45,
        },
    )
    assert response.status_code == 201, response.text


# ---------- validation ----------


def test_requires_login(client):
    assert client.get("/api/v1/candidates").status_code == 401
    assert client.post("/api/v1/candidates", json=CANDIDATE).status_code == 401


@pytest.mark.parametrize("yoe", [-1, 61])
def test_yoe_outside_0_to_60_is_rejected(interviewer_client, yoe):
    response = interviewer_client.post("/api/v1/candidates", json={**CANDIDATE, "yoe": yoe})
    assert response.status_code == 422


@pytest.mark.parametrize("yoe", [0, 60])
def test_yoe_boundaries_are_accepted(interviewer_client, yoe):
    response = interviewer_client.post("/api/v1/candidates", json={**CANDIDATE, "yoe": yoe})
    assert response.status_code == 201


def test_name_is_required_and_cannot_be_empty(interviewer_client):
    assert interviewer_client.post(
        "/api/v1/candidates", json={"yoe": 2}
    ).status_code == 422
    assert interviewer_client.post(
        "/api/v1/candidates", json={**CANDIDATE, "name": ""}
    ).status_code == 422


def test_unexpected_fields_are_rejected(interviewer_client):
    response = interviewer_client.post("/api/v1/candidates", json={**CANDIDATE, "salary": 5})
    assert response.status_code == 422


def test_notes_and_resume_are_optional(interviewer_client):
    response = interviewer_client.post("/api/v1/candidates", json={"name": "Min", "yoe": 1})
    assert response.status_code == 201
    assert response.json()["notes"] is None


def test_get_unknown_candidate_is_not_found(interviewer_client):
    response = interviewer_client.get("/api/v1/candidates/999999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_patch_unknown_candidate_is_not_found(interviewer_client):
    assert interviewer_client.patch("/api/v1/candidates/999999", json={"yoe": 1}).status_code == 404


# ---------- update and search ----------


def test_patch_changes_only_the_fields_sent(interviewer_client):
    created = interviewer_client.post("/api/v1/candidates", json=CANDIDATE).json()
    response = interviewer_client.patch(f"/api/v1/candidates/{created['id']}", json={"yoe": 7})
    assert response.status_code == 200
    body = response.json()
    assert body["yoe"] == 7
    assert body["name"] == "Jane Doe"
    assert body["notes"] == "Strong fundamentals."


def test_patch_rejects_negative_yoe(interviewer_client):
    created = interviewer_client.post("/api/v1/candidates", json=CANDIDATE).json()
    response = interviewer_client.patch(f"/api/v1/candidates/{created['id']}", json={"yoe": -2})
    assert response.status_code == 422


def test_search_filters_the_list_by_name(interviewer_client):
    interviewer_client.post("/api/v1/candidates", json=CANDIDATE)
    interviewer_client.post("/api/v1/candidates", json={**CANDIDATE, "name": "Bob Smith"})
    found = interviewer_client.get("/api/v1/candidates", params={"search": "jane"}).json()
    assert [c["name"] for c in found["items"]] == ["Jane Doe"]


def test_list_is_paginated(interviewer_client):
    for i in range(3):
        interviewer_client.post("/api/v1/candidates", json={**CANDIDATE, "name": f"C{i}"})
    page = interviewer_client.get("/api/v1/candidates", params={"page": 2, "page_size": 2}).json()
    assert page["total"] == 3
    assert len(page["items"]) == 1


# ---------- who can see and edit once an interview exists ----------


def _owner_other_admin(db_session, new_client):
    make_user(
        db_session, name="Owner", email="owner@test.local", password="password1", role="Interviewer"
    )
    make_user(
        db_session, name="Other", email="other@test.local", password="password1", role="Interviewer"
    )
    make_user(db_session, name="Boss", email="boss@test.local", password="password1", role="Admin")
    clients = {}
    for key, email in (("owner", "owner"), ("other", "other"), ("admin", "boss")):
        c = new_client()
        login(c, f"{email}@test.local", "password1")
        clients[key] = c
    candidate = clients["owner"].post("/api/v1/candidates", json=CANDIDATE).json()
    _interview_for(clients["owner"], candidate["id"])
    return clients, candidate


def test_owner_still_sees_notes_and_resume(db_session, new_client):
    clients, candidate = _owner_other_admin(db_session, new_client)
    body = clients["owner"].get(f"/api/v1/candidates/{candidate['id']}").json()
    assert body["notes"] == "Strong fundamentals."
    assert body["resume_text"] == "CV"


def test_other_interviewer_sees_neither_notes_nor_resume(db_session, new_client):
    clients, candidate = _owner_other_admin(db_session, new_client)
    body = clients["other"].get(f"/api/v1/candidates/{candidate['id']}").json()
    assert body["notes"] is None
    assert body["resume_text"] is None
    assert body["name"] == "Jane Doe"  # the basic fields stay visible


def test_other_interviewer_does_not_see_the_owners_interviews(db_session, new_client):
    clients, candidate = _owner_other_admin(db_session, new_client)
    other = clients["other"].get(f"/api/v1/candidates/{candidate['id']}").json()
    admin = clients["admin"].get(f"/api/v1/candidates/{candidate['id']}").json()
    assert other["interviews"] == []
    assert len(admin["interviews"]) == 1


def test_other_interviewer_cannot_edit_the_candidate(db_session, new_client):
    clients, candidate = _owner_other_admin(db_session, new_client)
    response = clients["other"].patch(
        f"/api/v1/candidates/{candidate['id']}", json={"notes": "overwritten"}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_owner_and_admin_can_edit_the_candidate(db_session, new_client):
    clients, candidate = _owner_other_admin(db_session, new_client)
    url = f"/api/v1/candidates/{candidate['id']}"
    assert clients["owner"].patch(url, json={"notes": "owner edit"}).status_code == 200
    assert clients["admin"].patch(url, json={"notes": "admin edit"}).status_code == 200


def test_any_interviewer_can_edit_a_candidate_with_no_interview(db_session, new_client):
    make_user(
        db_session, name="A", email="a@test.local", password="password1", role="Interviewer"
    )
    make_user(
        db_session, name="B", email="b@test.local", password="password1", role="Interviewer"
    )
    a, b = new_client(), new_client()
    login(a, "a@test.local", "password1")
    login(b, "b@test.local", "password1")
    candidate = a.post("/api/v1/candidates", json=CANDIDATE).json()
    response = b.patch(f"/api/v1/candidates/{candidate['id']}", json={"notes": "from B"})
    assert response.status_code == 200