"""Live-session question list: /api/v1/interviews/{id}/questions.

Rules checked here come from the "Interview questions" part of the testing split:
- a bank or ad-hoc question can be added while Scheduled; only ad-hoc while In Progress
- each entry has exactly one of question_id or adhoc_text
- a rating of 1-5 is allowed only on an Asked question
- replace, delete and reorder work while Scheduled and are refused for non-owners
- reordering keeps order_no unique with no gaps
"""

from tests.api.test_candidates import _new_client
from tests.conftest import login, make_user

BASE = "/api/v1"


# ---------------------------------------------------------------- helpers


def _bank_question(client, text="What is a closure?", tags=None):
    response = client.post(
        f"{BASE}/questions",
        json={
            "text": text,
            "category": "Core Technical",
            "difficulty": "Medium",
            "min_yoe": 0,
            "max_yoe": 10,
            "tags": tags or [],
            "expected_points": None,
            "follow_ups": None,
            "estimated_minutes": 10,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _new_interview(client):
    candidate = client.post(
        f"{BASE}/candidates",
        json={"name": "Jane Doe", "yoe": 3, "notes": None, "resume_text": None},
    ).json()
    response = client.post(
        f"{BASE}/interviews",
        json={
            "candidate_id": candidate["id"],
            "role": "Backend Engineer",
            "tech_stacks": ["Python"],
            "length_minutes": 60,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _add(client, interview_id, **body):
    return client.post(f"{BASE}/interviews/{interview_id}/questions", json=body)


def _add_adhoc(client, interview_id, text="Ad-hoc question"):
    response = _add(client, interview_id, adhoc_text=text)
    assert response.status_code == 201, response.text
    return response.json()


def _add_bank(client, interview_id, question_id):
    response = _add(client, interview_id, question_id=question_id)
    assert response.status_code == 201, response.text
    return response.json()


def _detail(client, interview_id):
    response = client.get(f"{BASE}/interviews/{interview_id}")
    assert response.status_code == 200, response.text
    return response.json()


def _ordered_ids(client, interview_id):
    questions = sorted(_detail(client, interview_id)["questions"], key=lambda q: q["order_no"])
    return [q["id"] for q in questions]


def _order_numbers(client, interview_id):
    return sorted(q["order_no"] for q in _detail(client, interview_id)["questions"])


def _start(client, interview_id):
    response = client.post(f"{BASE}/interviews/{interview_id}/start")
    assert response.status_code == 200, response.text


def _mark(client, interview_id, iq_id, **body):
    return client.patch(f"{BASE}/interviews/{interview_id}/questions/{iq_id}", json=body)


def _replace(client, interview_id, iq_id, question_id):
    return client.put(
        f"{BASE}/interviews/{interview_id}/questions/{iq_id}/replacement",
        json={"question_id": question_id},
    )


def _delete(client, interview_id, iq_id):
    return client.delete(f"{BASE}/interviews/{interview_id}/questions/{iq_id}")


def _reorder(client, interview_id, ids):
    return client.put(f"{BASE}/interviews/{interview_id}/questions/order", json={"ids": ids})


def _error_code(response):
    return response.json()["error"]["code"]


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


def _other_admin(db_session):
    make_user(
        db_session, name="Boss", email="boss@test.local", password="password1", role="Admin"
    )
    boss = _new_client(db_session)
    login(boss, "boss@test.local", "password1")
    return boss


# ------------------------------------------------- adding while Scheduled


def test_bank_question_can_be_added_while_scheduled(interviewer_client):
    question = _bank_question(interviewer_client)
    interview_id = _new_interview(interviewer_client)

    entry = _add_bank(interviewer_client, interview_id, question["id"])

    assert entry["question_id"] == question["id"]
    assert entry["adhoc_text"] is None
    assert entry["status"] == "Pending"
    assert entry["order_no"] == 1


def test_adhoc_question_can_be_added_while_scheduled(interviewer_client):
    interview_id = _new_interview(interviewer_client)

    entry = _add_adhoc(interviewer_client, interview_id, "Tell me about your last job.")

    assert entry["adhoc_text"] == "Tell me about your last job."
    assert entry["question_id"] is None
    assert entry["status"] == "Pending"


def test_new_entries_get_the_next_order_number(interviewer_client):
    question = _bank_question(interviewer_client)
    interview_id = _new_interview(interviewer_client)

    first = _add_adhoc(interviewer_client, interview_id, "First")
    second = _add_bank(interviewer_client, interview_id, question["id"])
    third = _add_adhoc(interviewer_client, interview_id, "Third")

    assert [first["order_no"], second["order_no"], third["order_no"]] == [1, 2, 3]


# --------------------------------------- adding while In Progress / later


def test_only_adhoc_questions_can_be_added_while_in_progress(interviewer_client):
    question = _bank_question(interviewer_client)
    interview_id = _new_interview(interviewer_client)
    _add_adhoc(interviewer_client, interview_id, "Opening question")
    _start(interviewer_client, interview_id)

    adhoc = _add(interviewer_client, interview_id, adhoc_text="Follow-up on the fly")
    bank = _add(interviewer_client, interview_id, question_id=question["id"])

    assert adhoc.status_code == 201
    assert bank.status_code == 409
    assert _error_code(bank) == "INVALID_STATUS"


def test_adhoc_question_is_refused_after_the_interview_is_completed(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    _add_adhoc(interviewer_client, interview_id)
    _start(interviewer_client, interview_id)
    interviewer_client.post(f"{BASE}/interviews/{interview_id}/end")

    response = _add(interviewer_client, interview_id, adhoc_text="Too late")

    assert response.status_code == 409
    assert _error_code(response) == "INVALID_STATUS"


def test_adhoc_question_is_refused_after_the_interview_is_cancelled(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    interviewer_client.post(f"{BASE}/interviews/{interview_id}/cancel")

    response = _add(interviewer_client, interview_id, adhoc_text="Too late")

    assert response.status_code == 409
    assert _error_code(response) == "INVALID_STATUS"


# ------------------------------- exactly one of question_id / adhoc_text


def test_entry_with_both_question_id_and_adhoc_text_is_refused(interviewer_client):
    question = _bank_question(interviewer_client)
    interview_id = _new_interview(interviewer_client)

    response = _add(
        interviewer_client, interview_id, question_id=question["id"], adhoc_text="Both set"
    )

    assert response.status_code == 409
    assert _error_code(response) == "CONFLICT"
    assert _detail(interviewer_client, interview_id)["questions"] == []


def test_entry_with_neither_question_id_nor_adhoc_text_is_refused(interviewer_client):
    interview_id = _new_interview(interviewer_client)

    response = _add(interviewer_client, interview_id)

    assert response.status_code == 409
    assert _error_code(response) == "CONFLICT"


def test_same_bank_question_cannot_be_on_the_list_twice(interviewer_client):
    question = _bank_question(interviewer_client)
    interview_id = _new_interview(interviewer_client)
    _add_bank(interviewer_client, interview_id, question["id"])

    response = _add(interviewer_client, interview_id, question_id=question["id"])

    assert response.status_code == 409
    assert _error_code(response) == "CONFLICT"


def test_unknown_bank_question_is_not_found(interviewer_client):
    interview_id = _new_interview(interviewer_client)

    response = _add(interviewer_client, interview_id, question_id=999999)

    assert response.status_code == 404
    assert _error_code(response) == "NOT_FOUND"


# ------------------------------------------ marking Asked / Skipped / rating


def test_asked_question_accepts_ratings_from_1_to_5(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    entry = _add_adhoc(interviewer_client, interview_id)
    _start(interviewer_client, interview_id)

    for rating in range(1, 6):
        response = _mark(
            interviewer_client, interview_id, entry["id"], status="Asked", rating=rating
        )
        assert response.status_code == 200, response.text
        assert response.json()["status"] == "Asked"
        assert response.json()["rating"] == rating


def test_rating_outside_1_to_5_is_rejected(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    entry = _add_adhoc(interviewer_client, interview_id)
    _start(interviewer_client, interview_id)

    for bad_rating in (0, 6, -1):
        response = _mark(
            interviewer_client, interview_id, entry["id"], status="Asked", rating=bad_rating
        )
        assert response.status_code == 422, bad_rating


def test_rating_on_a_skipped_question_is_rejected(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    entry = _add_adhoc(interviewer_client, interview_id)
    _start(interviewer_client, interview_id)

    response = _mark(interviewer_client, interview_id, entry["id"], status="Skipped", rating=3)

    assert response.status_code == 409
    assert _error_code(response) == "CONFLICT"


def test_rating_on_a_pending_question_is_rejected(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    entry = _add_adhoc(interviewer_client, interview_id)
    _start(interviewer_client, interview_id)

    response = _mark(interviewer_client, interview_id, entry["id"], rating=3)

    assert response.status_code == 409
    assert _error_code(response) == "CONFLICT"


def test_skipping_a_question_after_rating_it_clears_the_rating(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    entry = _add_adhoc(interviewer_client, interview_id)
    _start(interviewer_client, interview_id)
    _mark(interviewer_client, interview_id, entry["id"], status="Asked", rating=4)

    response = _mark(interviewer_client, interview_id, entry["id"], status="Skipped")

    assert response.status_code == 200
    assert response.json()["status"] == "Skipped"
    assert response.json()["rating"] is None


def test_asked_question_can_be_saved_with_notes_and_no_rating(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    entry = _add_adhoc(interviewer_client, interview_id)
    _start(interviewer_client, interview_id)

    response = _mark(
        interviewer_client, interview_id, entry["id"], status="Asked", notes="Hesitated at first."
    )

    assert response.status_code == 200
    assert response.json()["rating"] is None
    assert response.json()["notes"] == "Hesitated at first."


def test_status_must_be_pending_asked_or_skipped(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    entry = _add_adhoc(interviewer_client, interview_id)
    _start(interviewer_client, interview_id)

    response = _mark(interviewer_client, interview_id, entry["id"], status="Done")

    assert response.status_code == 409
    assert _error_code(response) == "CONFLICT"


def test_live_changes_are_refused_while_the_interview_is_scheduled(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    entry = _add_adhoc(interviewer_client, interview_id)

    response = _mark(interviewer_client, interview_id, entry["id"], status="Asked", rating=3)

    assert response.status_code == 409
    assert _error_code(response) == "INVALID_STATUS"


def test_marking_an_unknown_entry_is_not_found(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    _add_adhoc(interviewer_client, interview_id)
    _start(interviewer_client, interview_id)

    response = _mark(interviewer_client, interview_id, 999999, status="Asked", rating=3)

    assert response.status_code == 404
    assert _error_code(response) == "NOT_FOUND"


# ----------------------------------------- replace / delete while Scheduled


def test_owner_can_replace_a_question_while_scheduled(interviewer_client):
    first = _bank_question(interviewer_client, "Original question")
    replacement = _bank_question(interviewer_client, "Replacement question")
    interview_id = _new_interview(interviewer_client)
    entry = _add_bank(interviewer_client, interview_id, first["id"])

    response = _replace(interviewer_client, interview_id, entry["id"], replacement["id"])

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == entry["id"]
    assert body["question_id"] == replacement["id"]
    assert body["adhoc_text"] is None
    assert body["status"] == "Pending"
    assert body["order_no"] == entry["order_no"]


def test_adhoc_entry_can_be_replaced_with_a_bank_question(interviewer_client):
    question = _bank_question(interviewer_client)
    interview_id = _new_interview(interviewer_client)
    entry = _add_adhoc(interviewer_client, interview_id)

    response = _replace(interviewer_client, interview_id, entry["id"], question["id"])

    assert response.status_code == 200
    assert response.json()["question_id"] == question["id"]
    assert response.json()["adhoc_text"] is None


def test_replacement_with_a_question_already_on_the_list_is_refused(interviewer_client):
    first = _bank_question(interviewer_client, "Question one")
    second = _bank_question(interviewer_client, "Question two")
    interview_id = _new_interview(interviewer_client)
    entry = _add_bank(interviewer_client, interview_id, first["id"])
    _add_bank(interviewer_client, interview_id, second["id"])

    response = _replace(interviewer_client, interview_id, entry["id"], second["id"])

    assert response.status_code == 409
    assert _error_code(response) == "CONFLICT"


def test_replacement_with_an_unknown_question_is_not_found(interviewer_client):
    question = _bank_question(interviewer_client)
    interview_id = _new_interview(interviewer_client)
    entry = _add_bank(interviewer_client, interview_id, question["id"])

    response = _replace(interviewer_client, interview_id, entry["id"], 999999)

    assert response.status_code == 404


def test_owner_can_delete_an_entry_and_numbering_closes_the_gap(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    first = _add_adhoc(interviewer_client, interview_id, "One")
    middle = _add_adhoc(interviewer_client, interview_id, "Two")
    last = _add_adhoc(interviewer_client, interview_id, "Three")

    response = _delete(interviewer_client, interview_id, middle["id"])

    assert response.status_code == 204
    assert _ordered_ids(interviewer_client, interview_id) == [first["id"], last["id"]]
    assert _order_numbers(interviewer_client, interview_id) == [1, 2]


def test_deleting_an_unknown_entry_is_not_found(interviewer_client):
    interview_id = _new_interview(interviewer_client)

    response = _delete(interviewer_client, interview_id, 999999)

    assert response.status_code == 404


def test_replace_delete_reorder_and_bank_add_are_refused_after_the_interview_starts(
    interviewer_client,
):
    first = _bank_question(interviewer_client, "Question one")
    spare = _bank_question(interviewer_client, "Question two")
    interview_id = _new_interview(interviewer_client)
    entry = _add_bank(interviewer_client, interview_id, first["id"])
    _start(interviewer_client, interview_id)

    responses = [
        _replace(interviewer_client, interview_id, entry["id"], spare["id"]),
        _delete(interviewer_client, interview_id, entry["id"]),
        _reorder(interviewer_client, interview_id, [entry["id"]]),
        _add(interviewer_client, interview_id, question_id=spare["id"]),
    ]

    for response in responses:
        assert response.status_code == 409
        assert _error_code(response) == "INVALID_STATUS"
    assert _ordered_ids(interviewer_client, interview_id) == [entry["id"]]


# ------------------------------------------------------------- reordering


def test_reorder_changes_the_order_and_keeps_numbers_unique_without_gaps(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    ids = [_add_adhoc(interviewer_client, interview_id, f"Q{n}")["id"] for n in range(1, 5)]
    new_order = [ids[2], ids[0], ids[3], ids[1]]

    response = _reorder(interviewer_client, interview_id, new_order)

    assert response.status_code == 200, response.text
    assert _ordered_ids(interviewer_client, interview_id) == new_order
    assert _order_numbers(interviewer_client, interview_id) == [1, 2, 3, 4]


def test_reorder_twice_still_has_no_gaps_or_duplicates(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    ids = [_add_adhoc(interviewer_client, interview_id, f"Q{n}")["id"] for n in range(1, 4)]

    _reorder(interviewer_client, interview_id, list(reversed(ids)))
    response = _reorder(interviewer_client, interview_id, ids)

    assert response.status_code == 200
    assert _ordered_ids(interviewer_client, interview_id) == ids
    assert _order_numbers(interviewer_client, interview_id) == [1, 2, 3]


def test_reorder_must_list_every_entry_exactly_once(interviewer_client):
    interview_id = _new_interview(interviewer_client)
    a, b, c = (_add_adhoc(interviewer_client, interview_id, f"Q{n}")["id"] for n in range(3))

    missing = _reorder(interviewer_client, interview_id, [a, b])
    duplicated = _reorder(interviewer_client, interview_id, [a, a, b])
    unknown = _reorder(interviewer_client, interview_id, [a, b, c, 999999])

    for response in (missing, duplicated, unknown):
        assert response.status_code == 409
        assert _error_code(response) == "CONFLICT"
    assert _ordered_ids(interviewer_client, interview_id) == [a, b, c]


# ------------------------------------------------------------ non-owners


def _make_owned_list(owner):
    """An interview owned by `owner` with a bank entry and two ad-hoc entries."""
    question = _bank_question(owner, "Owner's bank question")
    spare = _bank_question(owner, "A spare bank question")
    interview_id = _new_interview(owner)
    entries = [
        _add_bank(owner, interview_id, question["id"]),
        _add_adhoc(owner, interview_id, "Owner ad-hoc one"),
        _add_adhoc(owner, interview_id, "Owner ad-hoc two"),
    ]
    return interview_id, [e["id"] for e in entries], spare["id"]


def _assert_every_change_is_forbidden(intruder, interview_id, entry_ids, spare_question_id):
    responses = [
        _add(intruder, interview_id, adhoc_text="Sneaky question"),
        _add(intruder, interview_id, question_id=spare_question_id),
        _replace(intruder, interview_id, entry_ids[0], spare_question_id),
        _delete(intruder, interview_id, entry_ids[1]),
        _reorder(intruder, interview_id, list(reversed(entry_ids))),
        _mark(intruder, interview_id, entry_ids[0], status="Asked", rating=5),
    ]
    for response in responses:
        assert response.status_code == 403
        assert _error_code(response) == "FORBIDDEN"


def test_another_interviewer_cannot_change_the_question_list(interviewer_client, db_session):
    interview_id, entry_ids, spare = _make_owned_list(interviewer_client)
    other = _other_interviewer(db_session)

    _assert_every_change_is_forbidden(other, interview_id, entry_ids, spare)

    assert _ordered_ids(interviewer_client, interview_id) == entry_ids


def test_admin_is_not_automatically_the_owner_of_the_question_list(
    interviewer_client, db_session
):
    interview_id, entry_ids, spare = _make_owned_list(interviewer_client)
    boss = _other_admin(db_session)

    _assert_every_change_is_forbidden(boss, interview_id, entry_ids, spare)

    assert _ordered_ids(interviewer_client, interview_id) == entry_ids


def test_live_updates_by_a_non_owner_are_forbidden_while_in_progress(
    interviewer_client, db_session
):
    interview_id, entry_ids, _ = _make_owned_list(interviewer_client)
    _start(interviewer_client, interview_id)
    other = _other_interviewer(db_session)

    response = _mark(other, interview_id, entry_ids[0], status="Asked", rating=1)
    adhoc = _add(other, interview_id, adhoc_text="Sneaky")

    assert response.status_code == 403
    assert adhoc.status_code == 403
