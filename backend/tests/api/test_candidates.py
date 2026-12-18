from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from tests.conftest import login, make_user

CANDIDATE = {"name": "Jane Doe", "yoe": 3, "notes": "Strong fundamentals.", "resume_text": "..."}


def _new_client(db_session) -> TestClient:
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)


def test_create_and_read_candidate_with_no_interview_is_open_to_anyone(interviewer_client):
    created = interviewer_client.post("/api/v1/candidates", json=CANDIDATE).json()
    response = interviewer_client.get(f"/api/v1/candidates/{created['id']}")
    assert response.status_code == 200
    assert response.json()["notes"] == "Strong fundamentals."


def test_list_candidates_returns_summary_only(interviewer_client):
    interviewer_client.post("/api/v1/candidates", json=CANDIDATE)
    response = interviewer_client.get("/api/v1/candidates")
    assert response.status_code == 200
    item = response.json()["items"][0]
    assert set(item.keys()) == {"id", "name", "yoe"}


def test_non_owner_cannot_see_notes_once_another_interviewer_has_an_interview(db_session):
    make_user(
        db_session, name="Owner", email="owner@test.local", password="password1", role="Interviewer"
    )
    make_user(
        db_session, name="Other", email="other@test.local", password="password1", role="Interviewer"
    )
    make_user(db_session, name="Boss", email="boss@test.local", password="password1", role="Admin")

    owner_client = _new_client(db_session)
    login(owner_client, "owner@test.local", "password1")
    candidate = owner_client.post("/api/v1/candidates", json=CANDIDATE).json()
    owner_client.post(
        "/api/v1/interviews",
        json={
            "candidate_id": candidate["id"],
            "role": "Backend Engineer",
            "tech_stacks": ["Python"],
            "length_minutes": 45,
        },
    )

    other_client = _new_client(db_session)
    login(other_client, "other@test.local", "password1")
    response = other_client.get(f"/api/v1/candidates/{candidate['id']}")
    assert response.status_code == 200
    assert response.json()["notes"] is None

    admin_client = _new_client(db_session)
    login(admin_client, "boss@test.local", "password1")
    admin_response = admin_client.get(f"/api/v1/candidates/{candidate['id']}")
    assert admin_response.json()["notes"] == "Strong fundamentals."
