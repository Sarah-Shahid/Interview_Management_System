from tests.api.test_candidates import _new_client
from tests.conftest import login, make_user


def _make_candidate(client, yoe=3):
    return client.post(
        "/api/v1/candidates",
        json={"name": "Jane Doe", "yoe": yoe, "notes": None, "resume_text": None},
    ).json()


def _make_interview(client, candidate_id, length_minutes=60, tech_stacks=None):
    return client.post(
        "/api/v1/interviews",
        json={
            "candidate_id": candidate_id,
            "role": "Backend Engineer",
            "tech_stacks": tech_stacks or ["Python"],
            "length_minutes": length_minutes,
        },
    ).json()


def test_create_interview_starts_as_scheduled(interviewer_client):
    candidate = _make_candidate(interviewer_client)
    interview = _make_interview(interviewer_client, candidate["id"])
    assert interview["status"] == "Scheduled"
    assert interview["total_minutes"] == 0


def test_only_owner_can_update_the_interview(interviewer_client, db_session):
    candidate = _make_candidate(interviewer_client)
    interview = _make_interview(interviewer_client, candidate["id"])

    make_user(
        db_session, name="Other", email="other@test.local", password="password1", role="Interviewer"
    )
    other = _new_client(db_session)
    login(other, "other@test.local", "password1")

    response = other.patch(f"/api/v1/interviews/{interview['id']}", json={"length_minutes": 30})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_cannot_start_an_interview_with_no_questions(interviewer_client):
    candidate = _make_candidate(interviewer_client)
    interview = _make_interview(interviewer_client, candidate["id"])
    response = interviewer_client.post(f"/api/v1/interviews/{interview['id']}/start")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INVALID_STATUS"


def test_full_lifecycle_produces_a_draft_feedback_report(admin_client):
    admin_client.post(
        "/api/v1/questions",
        json={
            "text": "What is a closure?",
            "category": "Core Technical",
            "difficulty": "Medium",
            "min_yoe": 0,
            "max_yoe": 10,
            "tags": ["Python"],
            "expected_points": None,
            "follow_ups": None,
            "estimated_minutes": 10,
        },
    )
    candidate = _make_candidate(admin_client)
    interview = _make_interview(admin_client, candidate["id"], length_minutes=60)

    rec = admin_client.post(f"/api/v1/interviews/{interview['id']}/recommendations")
    assert rec.status_code == 200
    questions = rec.json()["interview"]["questions"]
    assert len(questions) == 1
    iq_id = questions[0]["id"]

    start = admin_client.post(f"/api/v1/interviews/{interview['id']}/start")
    assert start.status_code == 200
    assert start.json()["status"] == "In Progress"

    mark = admin_client.patch(
        f"/api/v1/interviews/{interview['id']}/questions/{iq_id}",
        json={"status": "Asked", "rating": 5, "notes": "Great answer."},
    )
    assert mark.status_code == 200

    end = admin_client.post(f"/api/v1/interviews/{interview['id']}/end")
    assert end.status_code == 200
    assert end.json()["status"] == "Completed"

    feedback = admin_client.get(f"/api/v1/interviews/{interview['id']}/feedback")
    assert feedback.status_code == 200
    body = feedback.json()
    assert body["skill_ratings"]["Python"] == 5.0
    assert "Python" in body["strengths"]
    assert body["overall_rating"] is None


def test_cannot_edit_question_list_after_starting(interviewer_client):
    candidate = _make_candidate(interviewer_client)
    interview = _make_interview(interviewer_client, candidate["id"])
    interviewer_client.post(
        f"/api/v1/interviews/{interview['id']}/questions", json={"adhoc_text": "Warm-up chat"}
    )
    interviewer_client.post(f"/api/v1/interviews/{interview['id']}/start")

    response = interviewer_client.post(
        f"/api/v1/interviews/{interview['id']}/questions", json={"adhoc_text": "New one"}
    )
    assert response.status_code == 201  # ad-hoc additions are allowed while In Progress

    reorder = interviewer_client.put(
        f"/api/v1/interviews/{interview['id']}/questions/order", json={"ids": [1]}
    )
    assert reorder.status_code == 409


def test_cancel_only_allowed_while_scheduled(interviewer_client):
    candidate = _make_candidate(interviewer_client)
    interview = _make_interview(interviewer_client, candidate["id"])
    interviewer_client.post(
        f"/api/v1/interviews/{interview['id']}/questions", json={"adhoc_text": "Warm-up chat"}
    )
    interviewer_client.post(f"/api/v1/interviews/{interview['id']}/start")

    response = interviewer_client.post(f"/api/v1/interviews/{interview['id']}/cancel")
    assert response.status_code == 409
