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


# =====================================================================
# Additional tests (testing split: Interviews)
# =====================================================================

BASE = "/api/v1"


def _error_code(response):
    return response.json()["error"]["code"]


def _bank_question(client, text, tags=None, difficulty="Medium", minutes=10):
    response = client.post(
        f"{BASE}/questions",
        json={
            "text": text,
            "category": "Core Technical",
            "difficulty": difficulty,
            "min_yoe": 0,
            "max_yoe": 10,
            "tags": tags or [],
            "expected_points": None,
            "follow_ups": None,
            "estimated_minutes": minutes,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _post(client, interview_id, action):
    return client.post(f"{BASE}/interviews/{interview_id}/{action}")


def _status(client, interview_id):
    return client.get(f"{BASE}/interviews/{interview_id}").json()["status"]


def _add_adhoc(client, interview_id, text="Warm-up chat"):
    response = client.post(f"{BASE}/interviews/{interview_id}/questions", json={"adhoc_text": text})
    assert response.status_code == 201, response.text
    return response.json()


def _scheduled(client):
    candidate = _make_candidate(client)
    return _make_interview(client, candidate["id"])["id"]


def _in_progress(client):
    interview_id = _scheduled(client)
    _add_adhoc(client, interview_id)
    assert _post(client, interview_id, "start").status_code == 200
    return interview_id


def _completed(client):
    interview_id = _in_progress(client)
    assert _post(client, interview_id, "end").status_code == 200
    return interview_id


def _cancelled(client):
    interview_id = _scheduled(client)
    assert _post(client, interview_id, "cancel").status_code == 200
    return interview_id


def _other_interviewer(db_session):
    make_user(
        db_session,
        name="Other",
        email="other@test.local",
        password="password1",
        role="Interviewer",
    )
    other = _new_client(db_session)
    login(other, "other@test.local", "password1")
    return other


def _admin(db_session):
    make_user(
        db_session, name="Boss", email="boss@test.local", password="password1", role="Admin"
    )
    boss = _new_client(db_session)
    login(boss, "boss@test.local", "password1")
    return boss


# ------------------------------------------------ create and validate


def test_new_interview_records_owner_candidate_and_details(interviewer_client):
    candidate = _make_candidate(interviewer_client)
    interview = _make_interview(
        interviewer_client, candidate["id"], length_minutes=45, tech_stacks=["Python", "SQL"]
    )
    assert interview["status"] == "Scheduled"
    assert interview["role"] == "Backend Engineer"
    assert interview["tech_stacks"] == ["Python", "SQL"]
    assert interview["length_minutes"] == 45
    assert interview["candidate_id"] == candidate["id"]
    assert interview["questions"] == []


def test_interview_input_is_validated(interviewer_client):
    candidate = _make_candidate(interviewer_client)
    good = {
        "candidate_id": candidate["id"],
        "role": "Backend Engineer",
        "tech_stacks": ["Python"],
        "length_minutes": 60,
    }

    no_minutes = interviewer_client.post(f"{BASE}/interviews", json={**good, "length_minutes": 0})
    no_stacks = interviewer_client.post(f"{BASE}/interviews", json={**good, "tech_stacks": []})
    no_role = interviewer_client.post(f"{BASE}/interviews", json={**good, "role": ""})
    unknown = interviewer_client.post(f"{BASE}/interviews", json={**good, "candidate_id": 999999})

    assert no_minutes.status_code == 422
    assert no_stacks.status_code == 422
    assert no_role.status_code == 422
    assert unknown.status_code == 404
    assert _error_code(unknown) == "NOT_FOUND"


# ----------------------------------------------------------- listing


def test_list_can_be_filtered_by_status(interviewer_client):
    scheduled_id = _scheduled(interviewer_client)
    cancelled_id = _cancelled(interviewer_client)
    completed_id = _completed(interviewer_client)

    def ids_for(status):
        response = interviewer_client.get(f"{BASE}/interviews", params={"status": status})
        assert response.status_code == 200
        return {item["id"] for item in response.json()["items"]}

    assert ids_for("Scheduled") == {scheduled_id}
    assert ids_for("Cancelled") == {cancelled_id}
    assert ids_for("Completed") == {completed_id}
    assert ids_for("In Progress") == set()
    everything = interviewer_client.get(f"{BASE}/interviews").json()
    assert everything["total"] == 3


# -------------------------------------------- patching: owner, Scheduled


def test_owner_can_edit_a_scheduled_interview(interviewer_client):
    interview_id = _scheduled(interviewer_client)

    response = interviewer_client.patch(
        f"{BASE}/interviews/{interview_id}",
        json={"role": "Data Engineer", "tech_stacks": ["SQL"], "length_minutes": 30},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "Data Engineer"
    assert body["tech_stacks"] == ["SQL"]
    assert body["length_minutes"] == 30
    assert body["status"] == "Scheduled"


def test_interview_cannot_be_edited_once_it_has_started(interviewer_client):
    interview_id = _in_progress(interviewer_client)

    response = interviewer_client.patch(
        f"{BASE}/interviews/{interview_id}", json={"length_minutes": 30}
    )

    assert response.status_code == 409
    assert _error_code(response) == "INVALID_STATUS"


def test_completed_and_cancelled_interviews_cannot_be_edited(interviewer_client):
    for interview_id in (_completed(interviewer_client), _cancelled(interviewer_client)):
        response = interviewer_client.patch(
            f"{BASE}/interviews/{interview_id}", json={"role": "New role"}
        )
        assert response.status_code == 409
        assert _error_code(response) == "INVALID_STATUS"


# ------------------------------------------------- ownership and access


def test_admin_is_not_automatically_the_owner(interviewer_client, db_session):
    interview_id = _scheduled(interviewer_client)
    _add_adhoc(interviewer_client, interview_id)
    boss = _admin(db_session)

    attempts = [
        boss.patch(f"{BASE}/interviews/{interview_id}", json={"length_minutes": 30}),
        _post(boss, interview_id, "recommendations"),
        _post(boss, interview_id, "start"),
        _post(boss, interview_id, "cancel"),
    ]

    for response in attempts:
        assert response.status_code == 403
        assert _error_code(response) == "FORBIDDEN"
    assert boss.get(f"{BASE}/interviews/{interview_id}").status_code == 200  # may read
    assert _status(interviewer_client, interview_id) == "Scheduled"


def test_admin_cannot_end_someone_elses_running_interview(interviewer_client, db_session):
    interview_id = _in_progress(interviewer_client)
    boss = _admin(db_session)

    response = _post(boss, interview_id, "end")

    assert response.status_code == 403
    assert _error_code(response) == "FORBIDDEN"


def test_another_interviewer_cannot_read_or_change_the_interview(
    interviewer_client, db_session
):
    interview_id = _scheduled(interviewer_client)
    other = _other_interviewer(db_session)

    read = other.get(f"{BASE}/interviews/{interview_id}")
    change = other.patch(f"{BASE}/interviews/{interview_id}", json={"length_minutes": 30})
    start = _post(other, interview_id, "start")

    for response in (read, change, start):
        assert response.status_code == 403
        assert _error_code(response) == "FORBIDDEN"


def test_unknown_interview_is_not_found(interviewer_client):
    assert interviewer_client.get(f"{BASE}/interviews/999999").status_code == 404
    assert _post(interviewer_client, 999999, "start").status_code == 404


# ------------------------------------------------ allowed status moves


def test_scheduled_to_in_progress_to_completed_is_allowed(interviewer_client):
    interview_id = _scheduled(interviewer_client)
    _add_adhoc(interviewer_client, interview_id)

    started = _post(interviewer_client, interview_id, "start")
    ended = _post(interviewer_client, interview_id, "end")

    assert started.json()["status"] == "In Progress"
    assert started.json()["start_time"] is not None
    assert ended.json()["status"] == "Completed"
    assert ended.json()["end_time"] is not None


def test_scheduled_to_cancelled_is_allowed(interviewer_client):
    interview_id = _scheduled(interviewer_client)

    response = _post(interviewer_client, interview_id, "cancel")

    assert response.status_code == 200
    assert response.json()["status"] == "Cancelled"


# --------------------------------------------- refused status moves


def test_scheduled_interview_cannot_jump_straight_to_completed(interviewer_client):
    interview_id = _scheduled(interviewer_client)
    _add_adhoc(interviewer_client, interview_id)

    response = _post(interviewer_client, interview_id, "end")

    assert response.status_code == 409
    assert _error_code(response) == "INVALID_STATUS"
    assert _status(interviewer_client, interview_id) == "Scheduled"


def test_in_progress_interview_cannot_be_started_again_or_cancelled(interviewer_client):
    interview_id = _in_progress(interviewer_client)

    for action in ("start", "cancel"):
        response = _post(interviewer_client, interview_id, action)
        assert response.status_code == 409, action
        assert _error_code(response) == "INVALID_STATUS"


def test_completed_interview_cannot_move_again(interviewer_client):
    interview_id = _completed(interviewer_client)

    for action in ("start", "end", "cancel"):
        response = _post(interviewer_client, interview_id, action)
        assert response.status_code == 409, action
        assert _error_code(response) == "INVALID_STATUS"


def test_cancelled_interview_cannot_move_again(interviewer_client):
    interview_id = _cancelled(interviewer_client)

    for action in ("start", "end", "cancel"):
        response = _post(interviewer_client, interview_id, action)
        assert response.status_code == 409, action
        assert _error_code(response) == "INVALID_STATUS"


# ------------------------------------------------------- recommendations


def test_recommendations_replace_the_whole_list_and_can_be_re_run(interviewer_client):
    first = _bank_question(interviewer_client, "Python question one", ["Python"])
    second = _bank_question(interviewer_client, "Python question two", ["Python"])
    interview_id = _scheduled(interviewer_client)

    one = _post(interviewer_client, interview_id, "recommendations")
    assert one.status_code == 200
    generated = {q["question_id"] for q in one.json()["interview"]["questions"]}
    assert generated == {first["id"], second["id"]}

    _add_adhoc(interviewer_client, interview_id, "My own question")
    detail = interviewer_client.get(f"{BASE}/interviews/{interview_id}").json()
    assert len(detail["questions"]) == 3

    two = _post(interviewer_client, interview_id, "recommendations")
    assert two.status_code == 200
    questions = two.json()["interview"]["questions"]
    assert {q["question_id"] for q in questions} == {first["id"], second["id"]}
    assert all(q["adhoc_text"] is None for q in questions)
    assert sorted(q["order_no"] for q in questions) == [1, 2]
    assert all(q["status"] == "Pending" for q in questions)


def test_recommendations_are_filtered_by_the_interview_tech_stack(interviewer_client):
    python_q = _bank_question(interviewer_client, "A Python question", ["Python"])
    _bank_question(interviewer_client, "A Java question", ["Java"])
    generic = _bank_question(interviewer_client, "A generic question", [])
    interview_id = _scheduled(interviewer_client)

    result = _post(interviewer_client, interview_id, "recommendations").json()

    ids = {q["question_id"] for q in result["interview"]["questions"]}
    assert ids == {python_q["id"], generic["id"]}


def test_recommendations_fill_the_questions_total_minutes(interviewer_client):
    _bank_question(interviewer_client, "Python question one", ["Python"], minutes=10)
    _bank_question(interviewer_client, "Python question two", ["Python"], minutes=15)
    interview_id = _scheduled(interviewer_client)

    result = _post(interviewer_client, interview_id, "recommendations").json()

    assert result["interview"]["total_minutes"] == 25


def test_recommendations_are_refused_once_the_interview_has_started(interviewer_client):
    interview_id = _in_progress(interviewer_client)

    response = _post(interviewer_client, interview_id, "recommendations")

    assert response.status_code == 409
    assert _error_code(response) == "INVALID_STATUS"


def test_recommendation_still_works_after_a_question_has_been_asked(interviewer_client):
    # Regression test: a question asked in an earlier interview carries a "last used"
    # time, and the engine must be able to compare that with the current time.
    _bank_question(interviewer_client, "Python question", ["Python"])
    candidate = _make_candidate(interviewer_client)
    first_id = _make_interview(interviewer_client, candidate["id"])["id"]
    recommended = _post(interviewer_client, first_id, "recommendations").json()
    entry = recommended["interview"]["questions"][0]
    _post(interviewer_client, first_id, "start")
    interviewer_client.patch(
        f"{BASE}/interviews/{first_id}/questions/{entry['id']}",
        json={"status": "Asked", "rating": 4},
    )
    _post(interviewer_client, first_id, "end")

    second_id = _make_interview(interviewer_client, candidate["id"])["id"]
    response = _post(interviewer_client, second_id, "recommendations")

    assert response.status_code == 200, response.text
    assert len(response.json()["interview"]["questions"]) == 1


# ------------------------------------------------------- start and end


def test_start_is_refused_when_the_list_is_empty_and_status_stays_scheduled(interviewer_client):
    interview_id = _scheduled(interviewer_client)

    response = _post(interviewer_client, interview_id, "start")

    assert response.status_code == 409
    assert _error_code(response) == "INVALID_STATUS"
    assert _status(interviewer_client, interview_id) == "Scheduled"


def test_feedback_does_not_exist_until_the_interview_ends(interviewer_client):
    interview_id = _in_progress(interviewer_client)

    before = interviewer_client.get(f"{BASE}/interviews/{interview_id}/feedback")
    _post(interviewer_client, interview_id, "end")
    after = interviewer_client.get(f"{BASE}/interviews/{interview_id}/feedback")

    assert before.status_code == 404
    assert after.status_code == 200
    assert after.json()["overall_rating"] is None  # a draft, not yet final


def test_ending_an_interview_twice_does_not_create_a_second_draft(interviewer_client):
    interview_id = _completed(interviewer_client)

    again = _post(interviewer_client, interview_id, "end")

    assert again.status_code == 409
    assert interviewer_client.get(f"{BASE}/interviews/{interview_id}/feedback").status_code == 200
