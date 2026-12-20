from tests.api.test_candidates import _new_client
from tests.conftest import login, make_user

BASE = "/api/v1"


def _error_code(response):
    return response.json()["error"]["code"]


def _bank_question(client, text, difficulty, tags):
    response = client.post(
        f"{BASE}/questions",
        json={
            "text": text,
            "category": "Core Technical",
            "difficulty": difficulty,
            "min_yoe": 0,
            "max_yoe": 10,
            "tags": tags,
            "expected_points": None,
            "follow_ups": None,
            "estimated_minutes": 10,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _new_candidate(client, yoe=3):
    response = client.post(
        f"{BASE}/candidates",
        json={"name": "Jane Doe", "yoe": yoe, "notes": None, "resume_text": None},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _new_interview(client, candidate_id):
    response = client.post(
        f"{BASE}/interviews",
        json={
            "candidate_id": candidate_id,
            "role": "Backend Engineer",
            "tech_stacks": ["Python"],
            "length_minutes": 60,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _recommend(client, interview_id):
    response = client.post(f"{BASE}/interviews/{interview_id}/recommendations")
    assert response.status_code == 200, response.text
    return response.json()


def _question_ids_in_order(interview_detail):
    questions = sorted(interview_detail["questions"], key=lambda q: q["order_no"])
    return [q["question_id"] for q in questions]


# ----------------------------------------------------- existing tests


def test_interviewer_cannot_read_settings(interviewer_client):
    response = interviewer_client.get("/api/v1/settings")
    assert response.status_code == 403


def test_admin_can_read_default_settings(admin_client):
    response = admin_client.get("/api/v1/settings")
    assert response.status_code == 200
    body = response.json()
    assert body["score_weights"] == {"skill": 0.5, "difficulty": 0.3, "freshness": 0.2}
    assert body["freshness_window_days"] == 30
    assert body["ai_enabled"] is False


def test_score_weights_must_sum_to_one(admin_client):
    response = admin_client.patch(
        "/api/v1/settings",
        json={"score_weights": {"skill": 0.9, "difficulty": 0.3, "freshness": 0.2}},
    )
    assert response.status_code == 422


def test_updating_the_freshness_window(admin_client):
    response = admin_client.patch("/api/v1/settings", json={"freshness_window_days": 14})
    assert response.status_code == 200
    assert response.json()["freshness_window_days"] == 14


# ------------------------------------------- who may read and change


def test_interviewer_gets_forbidden_on_read(interviewer_client):
    response = interviewer_client.get(f"{BASE}/settings")
    assert response.status_code == 403
    assert _error_code(response) == "FORBIDDEN"


def test_interviewer_gets_forbidden_on_update_and_nothing_changes(interviewer_client, db_session):
    response = interviewer_client.patch(f"{BASE}/settings", json={"freshness_window_days": 7})
    assert response.status_code == 403
    assert _error_code(response) == "FORBIDDEN"

    make_user(db_session, name="Boss", email="boss@test.local", password="password1", role="Admin")
    boss = _new_client(db_session)
    login(boss, "boss@test.local", "password1")
    assert boss.get(f"{BASE}/settings").json()["freshness_window_days"] == 30


def test_anonymous_user_cannot_read_or_change_settings(client):
    read = client.get(f"{BASE}/settings")
    write = client.patch(f"{BASE}/settings", json={"freshness_window_days": 7})
    assert read.status_code == 401
    assert write.status_code == 401
    assert _error_code(read) == "NOT_AUTHENTICATED"


# --------------------------------------------------- score weights


def test_valid_weights_are_saved_and_returned(admin_client):
    new_weights = {"skill": 0.4, "difficulty": 0.4, "freshness": 0.2}
    response = admin_client.patch(f"{BASE}/settings", json={"score_weights": new_weights})
    assert response.status_code == 200
    assert response.json()["score_weights"] == new_weights
    assert admin_client.get(f"{BASE}/settings").json()["score_weights"] == new_weights


def test_weights_that_add_up_to_less_than_one_are_rejected(admin_client):
    response = admin_client.patch(
        f"{BASE}/settings",
        json={"score_weights": {"skill": 0.3, "difficulty": 0.3, "freshness": 0.3}},
    )
    assert response.status_code == 422
    assert _error_code(response) == "VALIDATION_ERROR"


def test_a_weight_below_zero_or_above_one_is_rejected(admin_client):
    negative = admin_client.patch(
        f"{BASE}/settings",
        json={"score_weights": {"skill": -0.1, "difficulty": 0.6, "freshness": 0.5}},
    )
    above_one = admin_client.patch(
        f"{BASE}/settings",
        json={"score_weights": {"skill": 1.5, "difficulty": -0.3, "freshness": -0.2}},
    )
    assert negative.status_code == 422
    assert above_one.status_code == 422


def test_all_three_weights_are_required(admin_client):
    response = admin_client.patch(
        f"{BASE}/settings", json={"score_weights": {"skill": 0.5, "difficulty": 0.5}}
    )
    assert response.status_code == 422


def test_rejected_weight_update_leaves_the_old_weights(admin_client):
    admin_client.patch(
        f"{BASE}/settings",
        json={"score_weights": {"skill": 0.9, "difficulty": 0.3, "freshness": 0.2}},
    )
    body = admin_client.get(f"{BASE}/settings").json()
    assert body["score_weights"] == {"skill": 0.5, "difficulty": 0.3, "freshness": 0.2}


# ------------------------------------------------- freshness window


def test_freshness_window_cannot_be_negative(admin_client):
    response = admin_client.patch(f"{BASE}/settings", json={"freshness_window_days": -1})
    assert response.status_code == 422


def test_changing_the_window_leaves_the_weights_alone(admin_client):
    admin_client.patch(f"{BASE}/settings", json={"freshness_window_days": 10})
    body = admin_client.get(f"{BASE}/settings").json()
    assert body["freshness_window_days"] == 10
    assert body["score_weights"] == {"skill": 0.5, "difficulty": 0.3, "freshness": 0.2}


# ---------------- a settings change only affects LATER recommendations


def test_weight_change_only_affects_recommendations_generated_afterwards(admin_client):
    # Candidate is Mid (3 years) so the target difficulty is Medium.
    # With the default weights the Python/Hard question scores 0.85 and the
    # untagged/Medium question 0.75, so the Python question comes first.
    # With difficulty-only weights they score 0.5 and 1.0, so the order flips.
    python_hard = _bank_question(admin_client, "Python hard question", "Hard", ["Python"])
    generic_medium = _bank_question(admin_client, "Generic medium question", "Medium", [])
    interview_id = _new_interview(admin_client, _new_candidate(admin_client)["id"])

    first = _recommend(admin_client, interview_id)["interview"]
    assert _question_ids_in_order(first) == [python_hard["id"], generic_medium["id"]]

    changed = admin_client.patch(
        f"{BASE}/settings",
        json={"score_weights": {"skill": 0.0, "difficulty": 1.0, "freshness": 0.0}},
    )
    assert changed.status_code == 200

    stored = admin_client.get(f"{BASE}/interviews/{interview_id}").json()
    assert _question_ids_in_order(stored) == [python_hard["id"], generic_medium["id"]]

    second = _recommend(admin_client, interview_id)["interview"]
    assert _question_ids_in_order(second) == [generic_medium["id"], python_hard["id"]]


def test_freshness_window_change_only_affects_recommendations_generated_afterwards(
    admin_client,
):
    # A question asked today has freshness 0.0 inside a 30-day window.
    # With the window set to 0 (decay off) a later recommendation sees 1.0.
    question = _bank_question(admin_client, "Python question", "Medium", ["Python"])
    candidate = _new_candidate(admin_client)

    first_id = _new_interview(admin_client, candidate["id"])
    entry = _recommend(admin_client, first_id)["interview"]["questions"][0]
    admin_client.post(f"{BASE}/interviews/{first_id}/start")
    admin_client.patch(
        f"{BASE}/interviews/{first_id}/questions/{entry['id']}",
        json={"status": "Asked", "rating": 4},
    )
    admin_client.post(f"{BASE}/interviews/{first_id}/end")

    second_id = _new_interview(admin_client, candidate["id"])
    before = _recommend(admin_client, second_id)["interview"]["questions"][0]
    assert before["question_id"] == question["id"]
    assert before["reasons"]["freshness"] == 0.0

    admin_client.patch(f"{BASE}/settings", json={"freshness_window_days": 0})

    third_id = _new_interview(admin_client, candidate["id"])
    after = _recommend(admin_client, third_id)["interview"]["questions"][0]
    assert after["reasons"]["freshness"] == 1.0
