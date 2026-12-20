from tests.api.test_candidates import _new_client
from tests.conftest import login, make_user


def _completed_interview(client):
    client.post(
        "/api/v1/questions",
        json={
            "text": "Explain REST.",
            "category": "Core Technical",
            "difficulty": "Easy",
            "min_yoe": 0,
            "max_yoe": 10,
            "tags": [],
            "expected_points": None,
            "follow_ups": None,
            "estimated_minutes": 10,
        },
    )
    candidate = client.post(
        "/api/v1/candidates", json={"name": "Jane", "yoe": 1, "notes": None, "resume_text": None}
    ).json()
    interview = client.post(
        "/api/v1/interviews",
        json={
            "candidate_id": candidate["id"],
            "role": "QA",
            "tech_stacks": ["General"],
            "length_minutes": 30,
        },
    ).json()
    rec = client.post(f"/api/v1/interviews/{interview['id']}/recommendations").json()
    iq_id = rec["interview"]["questions"][0]["id"]
    client.post(f"/api/v1/interviews/{interview['id']}/start")
    client.patch(
        f"/api/v1/interviews/{interview['id']}/questions/{iq_id}",
        json={"status": "Asked", "rating": 4, "notes": "Good."},
    )
    client.post(f"/api/v1/interviews/{interview['id']}/end")
    return interview["id"]


def test_pdf_export_rejected_before_feedback_is_final(admin_client):
    interview_id = _completed_interview(admin_client)
    response = admin_client.get(f"/api/v1/interviews/{interview_id}/feedback/pdf")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


def test_saving_feedback_requires_an_overall_rating_of_1_to_5(admin_client):
    interview_id = _completed_interview(admin_client)
    response = admin_client.put(
        f"/api/v1/interviews/{interview_id}/feedback",
        json={
            "strengths": ["General"],
            "gaps": [],
            "overall_rating": 0,
            "final_text": "Looks good.",
        },
    )
    assert response.status_code == 422


def test_pdf_export_succeeds_after_feedback_is_final(admin_client):
    interview_id = _completed_interview(admin_client)
    admin_client.put(
        f"/api/v1/interviews/{interview_id}/feedback",
        json={
            "strengths": ["General"],
            "gaps": [],
            "overall_rating": 4,
            "final_text": "Looks good.",
        },
    )
    response = admin_client.get(f"/api/v1/interviews/{interview_id}/feedback/pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"


# =====================================================================
# Additional tests (testing split: Feedback + PDF export)
# =====================================================================

BASE = "/api/v1"


def _error_code(response):
    return response.json()["error"]["code"]


def _bank_question_body(text, tags):
    return {
        "text": text,
        "category": "Core Technical",
        "difficulty": "Medium",
        "min_yoe": 0,
        "max_yoe": 10,
        "tags": tags,
        "expected_points": None,
        "follow_ups": None,
        "estimated_minutes": 5,
    }


def _run_interview(client, entries):
    """Create, run and end an interview, then return its id.

    Each entry is a dict. Use "adhoc" for an ad-hoc question, otherwise "text" and
    "tags" for a bank question. Optional "status" (Asked by default; Pending leaves the
    question untouched) and "rating".
    """
    candidate = client.post(
        f"{BASE}/candidates",
        json={"name": "Jane", "yoe": 3, "notes": None, "resume_text": None},
    ).json()
    interview = client.post(
        f"{BASE}/interviews",
        json={
            "candidate_id": candidate["id"],
            "role": "Backend Engineer",
            "tech_stacks": ["Python"],
            "length_minutes": 120,
        },
    ).json()
    interview_id = interview["id"]

    iq_ids = []
    for entry in entries:
        if "adhoc" in entry:
            response = client.post(
                f"{BASE}/interviews/{interview_id}/questions", json={"adhoc_text": entry["adhoc"]}
            )
        else:
            question = client.post(
                f"{BASE}/questions", json=_bank_question_body(entry["text"], entry["tags"])
            )
            assert question.status_code == 201, question.text
            response = client.post(
                f"{BASE}/interviews/{interview_id}/questions",
                json={"question_id": question.json()["id"]},
            )
        assert response.status_code == 201, response.text
        iq_ids.append(response.json()["id"])

    assert client.post(f"{BASE}/interviews/{interview_id}/start").status_code == 200
    for iq_id, entry in zip(iq_ids, entries, strict=True):
        status = entry.get("status", "Asked")
        if status == "Pending":
            continue
        body = {"status": status}
        if "rating" in entry:
            body["rating"] = entry["rating"]
        response = client.patch(f"{BASE}/interviews/{interview_id}/questions/{iq_id}", json=body)
        assert response.status_code == 200, response.text
    assert client.post(f"{BASE}/interviews/{interview_id}/end").status_code == 200
    return interview_id


def _draft(client, interview_id):
    response = client.get(f"{BASE}/interviews/{interview_id}/feedback")
    assert response.status_code == 200, response.text
    return response.json()


def _final_body(**overrides):
    body = {
        "strengths": ["Python"],
        "gaps": [],
        "overall_rating": 4,
        "final_text": "Solid candidate.",
    }
    body.update(overrides)
    return body


def _save(client, interview_id, **overrides):
    return client.put(f"{BASE}/interviews/{interview_id}/feedback", json=_final_body(**overrides))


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


# ------------------------------------------------- the draft report


def test_draft_averages_ratings_per_tag(interviewer_client):
    interview_id = _run_interview(
        interviewer_client,
        [
            {"text": "Python one", "tags": ["Python"], "rating": 5},
            {"text": "Python two", "tags": ["Python"], "rating": 3},
            {"text": "SQL one", "tags": ["SQL"], "rating": 2},
        ],
    )

    draft = _draft(interviewer_client, interview_id)

    assert draft["skill_ratings"] == {"Python": 4.0, "SQL": 2.0}


def test_a_question_with_two_tags_counts_toward_both(interviewer_client):
    interview_id = _run_interview(
        interviewer_client,
        [
            {"text": "Both tags", "tags": ["Python", "SQL"], "rating": 5},
            {"text": "Python only", "tags": ["Python"], "rating": 3},
        ],
    )

    draft = _draft(interviewer_client, interview_id)

    assert draft["skill_ratings"] == {"Python": 4.0, "SQL": 5.0}


def test_strength_is_4_or_more_and_gap_is_below_3(interviewer_client):
    interview_id = _run_interview(
        interviewer_client,
        [
            # Python averages exactly 4.0 -> strength (boundary)
            {"text": "Python one", "tags": ["Python"], "rating": 4},
            {"text": "Python two", "tags": ["Python"], "rating": 4},
            # SQL averages 2.0 -> gap
            {"text": "SQL one", "tags": ["SQL"], "rating": 2},
            # JavaScript averages exactly 3.0 -> neither (boundary)
            {"text": "JS one", "tags": ["JavaScript"], "rating": 3},
            {"text": "JS two", "tags": ["JavaScript"], "rating": 3},
            # Java averages 3.75 -> just under a strength, so neither
            {"text": "Java one", "tags": ["Java"], "rating": 4},
            {"text": "Java two", "tags": ["Java"], "rating": 4},
            {"text": "Java three", "tags": ["Java"], "rating": 4},
            {"text": "Java four", "tags": ["Java"], "rating": 3},
            # React averages 2.5 -> gap
            {"text": "React one", "tags": ["React"], "rating": 3},
            {"text": "React two", "tags": ["React"], "rating": 2},
        ],
    )

    draft = _draft(interviewer_client, interview_id)

    assert draft["skill_ratings"] == {
        "Python": 4.0,
        "SQL": 2.0,
        "JavaScript": 3.0,
        "Java": 3.75,
        "React": 2.5,
    }
    assert draft["strengths"] == ["Python"]
    assert sorted(draft["gaps"]) == ["React", "SQL"]


def test_untagged_and_adhoc_questions_count_toward_general(interviewer_client):
    interview_id = _run_interview(
        interviewer_client,
        [
            {"text": "Untagged bank question", "tags": [], "rating": 5},
            {"adhoc": "My own question", "rating": 3},
            {"text": "Tagged question", "tags": ["Python"], "rating": 2},
        ],
    )

    draft = _draft(interviewer_client, interview_id)

    assert draft["skill_ratings"] == {"General": 4.0, "Python": 2.0}
    assert draft["strengths"] == ["General"]
    assert draft["gaps"] == ["Python"]


def test_skipped_unrated_and_pending_questions_are_ignored(interviewer_client):
    interview_id = _run_interview(
        interviewer_client,
        [
            {"text": "Rated", "tags": ["Python"], "rating": 4},
            {"text": "Skipped", "tags": ["Python"], "status": "Skipped"},
            {"text": "Asked, no rating", "tags": ["Python"]},
            {"text": "Never reached", "tags": ["Python"], "status": "Pending"},
            {"adhoc": "Skipped ad-hoc", "status": "Skipped"},
        ],
    )

    draft = _draft(interviewer_client, interview_id)

    assert draft["skill_ratings"] == {"Python": 4.0}


def test_draft_has_no_overall_rating_until_it_is_saved(interviewer_client):
    interview_id = _run_interview(
        interviewer_client, [{"text": "Python one", "tags": ["Python"], "rating": 4}]
    )

    draft = _draft(interviewer_client, interview_id)

    assert draft["overall_rating"] is None
    assert draft["interview_id"] == interview_id
    assert draft["ai_assisted"] is False
    assert draft["final_text"]  # a template text to start from


# ---------------------------------------------------- saving final


def test_owner_can_save_final_feedback_and_read_it_back(interviewer_client):
    interview_id = _run_interview(
        interviewer_client, [{"text": "Python one", "tags": ["Python"], "rating": 4}]
    )

    saved = _save(
        interviewer_client,
        interview_id,
        strengths=["Python"],
        gaps=["SQL"],
        overall_rating=5,
        final_text="Hire.",
    )

    assert saved.status_code == 200, saved.text
    again = _draft(interviewer_client, interview_id)
    assert again["overall_rating"] == 5
    assert again["strengths"] == ["Python"]
    assert again["gaps"] == ["SQL"]
    assert again["final_text"] == "Hire."


def test_overall_rating_must_be_between_1_and_5(interviewer_client):
    interview_id = _run_interview(
        interviewer_client, [{"text": "Python one", "tags": ["Python"], "rating": 4}]
    )

    for bad_rating in (0, 6, -1):
        response = _save(interviewer_client, interview_id, overall_rating=bad_rating)
        assert response.status_code == 422, bad_rating
        assert _error_code(response) == "VALIDATION_ERROR"
    assert _draft(interviewer_client, interview_id)["overall_rating"] is None

    for good_rating in (1, 5):
        response = _save(interviewer_client, interview_id, overall_rating=good_rating)
        assert response.status_code == 200


def test_overall_rating_is_required(interviewer_client):
    interview_id = _run_interview(
        interviewer_client, [{"text": "Python one", "tags": ["Python"], "rating": 4}]
    )
    body = _final_body()
    del body["overall_rating"]

    response = interviewer_client.put(f"{BASE}/interviews/{interview_id}/feedback", json=body)

    assert response.status_code == 422


def test_final_text_cannot_be_empty(interviewer_client):
    interview_id = _run_interview(
        interviewer_client, [{"text": "Python one", "tags": ["Python"], "rating": 4}]
    )

    response = _save(interviewer_client, interview_id, final_text="")

    assert response.status_code == 422


def test_only_the_owner_can_save_feedback(interviewer_client, db_session):
    interview_id = _run_interview(
        interviewer_client, [{"text": "Python one", "tags": ["Python"], "rating": 4}]
    )
    other = _other_interviewer(db_session)
    boss = _admin(db_session)

    from_other = _save(other, interview_id)
    from_admin = _save(boss, interview_id)

    for response in (from_other, from_admin):
        assert response.status_code == 403
        assert _error_code(response) == "FORBIDDEN"
    assert _draft(interviewer_client, interview_id)["overall_rating"] is None


def test_saving_feedback_before_the_interview_ends_is_not_found(interviewer_client):
    candidate = interviewer_client.post(
        f"{BASE}/candidates",
        json={"name": "Jane", "yoe": 3, "notes": None, "resume_text": None},
    ).json()
    interview = interviewer_client.post(
        f"{BASE}/interviews",
        json={
            "candidate_id": candidate["id"],
            "role": "QA",
            "tech_stacks": ["Python"],
            "length_minutes": 30,
        },
    ).json()

    response = _save(interviewer_client, interview["id"])

    assert response.status_code == 404
    assert _error_code(response) == "NOT_FOUND"


# --------------------------------------------------------- who can read


def test_another_interviewer_cannot_read_feedback_or_pdf(interviewer_client, db_session):
    interview_id = _run_interview(
        interviewer_client, [{"text": "Python one", "tags": ["Python"], "rating": 4}]
    )
    _save(interviewer_client, interview_id)
    other = _other_interviewer(db_session)

    read = other.get(f"{BASE}/interviews/{interview_id}/feedback")
    pdf = other.get(f"{BASE}/interviews/{interview_id}/feedback/pdf")

    for response in (read, pdf):
        assert response.status_code == 403
        assert _error_code(response) == "FORBIDDEN"


def test_admin_can_read_feedback_and_pdf_of_any_interview(interviewer_client, db_session):
    interview_id = _run_interview(
        interviewer_client, [{"text": "Python one", "tags": ["Python"], "rating": 4}]
    )
    _save(interviewer_client, interview_id)
    boss = _admin(db_session)

    read = boss.get(f"{BASE}/interviews/{interview_id}/feedback")
    pdf = boss.get(f"{BASE}/interviews/{interview_id}/feedback/pdf")

    assert read.status_code == 200
    assert pdf.status_code == 200


def test_feedback_of_an_unknown_interview_is_not_found(interviewer_client):
    assert interviewer_client.get(f"{BASE}/interviews/999999/feedback").status_code == 404
    assert interviewer_client.get(f"{BASE}/interviews/999999/feedback/pdf").status_code == 404


# -------------------------------------------------------- PDF export


def test_pdf_is_refused_until_feedback_is_final_then_returns_a_real_pdf(interviewer_client):
    interview_id = _run_interview(
        interviewer_client, [{"text": "Python one", "tags": ["Python"], "rating": 4}]
    )
    url = f"{BASE}/interviews/{interview_id}/feedback/pdf"

    before = interviewer_client.get(url)
    assert before.status_code == 409
    assert _error_code(before) == "CONFLICT"

    _save(interviewer_client, interview_id)
    after = interviewer_client.get(url)

    assert after.status_code == 200
    assert after.headers["content-type"] == "application/pdf"
    assert after.content.startswith(b"%PDF")
    assert len(after.content) > 500
