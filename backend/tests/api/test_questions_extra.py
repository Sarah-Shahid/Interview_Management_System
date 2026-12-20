HEADER = (
    "text,category,difficulty,min_yoe,max_yoe,tags,expected_points,follow_ups,estimated_minutes"
)

QUESTION = {
    "text": "Explain Python's GIL.",
    "category": "Core Technical",
    "difficulty": "Medium",
    "min_yoe": 1,
    "max_yoe": 5,
    "tags": ["Python"],
    "expected_points": "Mentions threads and the interpreter lock.",
    "follow_ups": "How would you work around it?",
    "estimated_minutes": 10,
}


def _upload(client, content: str | bytes):
    raw = content.encode() if isinstance(content, str) else content
    return client.post(
        "/api/v1/questions/import", files={"file": ("questions.csv", raw, "text/csv")}
    )


def _row(text, category="Warm-up", difficulty="Easy", min_yoe="0", max_yoe="5", tags="Python",
         minutes="5"):
    return f"{text},{category},{difficulty},{min_yoe},{max_yoe},{tags},,,{minutes}\n"


# ---------- CSV import ----------


def test_only_admin_can_import_a_csv(interviewer_client):
    response = _upload(interviewer_client, HEADER + "\n" + _row("Q1"))
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_import_requires_login(client):
    assert _upload(client, HEADER + "\n").status_code == 401


def test_wrong_header_rejects_the_whole_file(admin_client):
    bad_header = HEADER.replace("category", "type")
    response = _upload(admin_client, bad_header + "\n" + _row("Q1"))
    assert response.status_code == 409
    assert "Header row" in response.json()["error"]["message"]
    assert admin_client.get("/api/v1/questions").json()["total"] == 0


def test_file_over_2_mb_is_refused(admin_client):
    response = _upload(admin_client, b"x" * (2 * 1024 * 1024 + 1))
    assert response.status_code == 409
    assert "2 MB" in response.json()["error"]["message"]


def test_header_only_file_imports_nothing(admin_client):
    response = _upload(admin_client, HEADER + "\n")
    assert response.status_code == 200
    assert response.json() == {"imported": 0, "rejected": []}


def test_valid_rows_are_saved_and_rejected_rows_are_numbered(admin_client):
    csv_text = (
        HEADER + "\n"
        + _row("Good one")  # row 1
        + _row("Bad range", min_yoe="9", max_yoe="1")  # row 2
        + _row("Good two")  # row 3
        + _row("Bad minutes", minutes="abc")  # row 4
    )
    body = _upload(admin_client, csv_text).json()
    assert body["imported"] == 2
    assert [r["row"] for r in body["rejected"]] == [2, 4]
    assert admin_client.get("/api/v1/questions").json()["total"] == 2


def test_duplicate_text_inside_one_file_is_rejected(admin_client):
    csv_text = HEADER + "\n" + _row("Same text") + _row("Same text")
    body = _upload(admin_client, csv_text).json()
    assert body["imported"] == 1
    assert body["rejected"][0]["row"] == 2
    assert "Duplicate" in body["rejected"][0]["reason"]


def test_duplicate_of_an_existing_question_is_rejected(admin_client):
    admin_client.post("/api/v1/questions", json=QUESTION)
    csv_text = HEADER + "\n" + _row(QUESTION["text"])
    body = _upload(admin_client, csv_text).json()
    assert body["imported"] == 0
    assert "Duplicate" in body["rejected"][0]["reason"]


def test_non_numeric_yoe_is_rejected(admin_client):
    body = _upload(admin_client, HEADER + "\n" + _row("Q1", min_yoe="two")).json()
    assert body["imported"] == 0
    assert len(body["rejected"]) == 1


def test_zero_minutes_is_rejected(admin_client):
    body = _upload(admin_client, HEADER + "\n" + _row("Q1", minutes="0")).json()
    assert body["imported"] == 0
    assert body["rejected"][0]["row"] == 1


def test_semicolon_separated_tags_become_separate_tags(admin_client):
    _upload(admin_client, HEADER + "\n" + _row("Q1", tags="Python;SQL"))
    item = admin_client.get("/api/v1/questions").json()["items"][0]
    assert item["tags"] == ["Python", "SQL"]


def test_row_with_an_invalid_category_is_rejected_not_a_server_error(admin_client):
    # Documented behaviour: each row is validated independently, bad rows are
    # reported, and valid rows in the same file are still saved.
    csv_text = HEADER + "\n" + _row("Good") + _row("Bad", category="Bogus Stage")
    response = _upload(admin_client, csv_text)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["imported"] == 1
    assert body["rejected"][0]["row"] == 2


def test_row_with_an_invalid_difficulty_is_rejected_not_a_server_error(admin_client):
    csv_text = HEADER + "\n" + _row("Good") + _row("Bad", difficulty="Impossible")
    response = _upload(admin_client, csv_text)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["imported"] == 1
    assert body["rejected"][0]["row"] == 2


# ---------- question API ----------


def test_invalid_category_is_refused(interviewer_client):
    response = interviewer_client.post(
        "/api/v1/questions", json={**QUESTION, "category": "Bogus Stage"}
    )
    assert response.status_code == 409


def test_invalid_difficulty_is_refused(interviewer_client):
    response = interviewer_client.post(
        "/api/v1/questions", json={**QUESTION, "difficulty": "Impossible"}
    )
    assert response.status_code == 409


def test_zero_estimated_minutes_is_refused(interviewer_client):
    response = interviewer_client.post(
        "/api/v1/questions", json={**QUESTION, "estimated_minutes": 0}
    )
    assert response.status_code == 422


def test_empty_text_is_refused(interviewer_client):
    response = interviewer_client.post("/api/v1/questions", json={**QUESTION, "text": ""})
    assert response.status_code == 422


def test_tags_are_deduplicated_ignoring_case_and_blanks(interviewer_client):
    body = interviewer_client.post(
        "/api/v1/questions", json={**QUESTION, "tags": ["python", "Python", " ", "SQL"]}
    ).json()
    assert len(body["tags"]) == 2
    assert "SQL" in body["tags"]


def test_question_without_tags_is_allowed(interviewer_client):
    response = interviewer_client.post("/api/v1/questions", json={**QUESTION, "tags": []})
    assert response.status_code == 201
    assert response.json()["tags"] == []


def test_get_unknown_question_is_not_found(interviewer_client):
    response = interviewer_client.get("/api/v1/questions/999999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_patch_unknown_question_is_not_found(admin_client):
    assert admin_client.patch("/api/v1/questions/999999", json={"active": False}).status_code == 404


def test_admin_can_edit_tags_and_text(admin_client):
    created = admin_client.post("/api/v1/questions", json=QUESTION).json()
    response = admin_client.patch(
        f"/api/v1/questions/{created['id']}", json={"text": "Edited", "tags": ["Go"]}
    )
    assert response.status_code == 200
    assert response.json()["text"] == "Edited"
    assert response.json()["tags"] == ["Go"]


def test_patch_cannot_make_the_yoe_range_inverted(admin_client):
    created = admin_client.post("/api/v1/questions", json=QUESTION).json()
    response = admin_client.patch(f"/api/v1/questions/{created['id']}", json={"max_yoe": 0})
    assert response.status_code == 409  # min_yoe is still 1


def test_deactivated_question_is_kept_but_filtered_out_of_active_lists(admin_client):
    created = admin_client.post("/api/v1/questions", json=QUESTION).json()
    admin_client.patch(f"/api/v1/questions/{created['id']}", json={"active": False})
    active = admin_client.get("/api/v1/questions", params={"active": "true"}).json()
    inactive = admin_client.get("/api/v1/questions", params={"active": "false"}).json()
    assert active["total"] == 0
    assert inactive["total"] == 1
    # Still readable by id, so old interviews can keep pointing at it.
    assert admin_client.get(f"/api/v1/questions/{created['id']}").status_code == 200


def test_filter_by_category_and_difficulty(admin_client):
    admin_client.post("/api/v1/questions", json=QUESTION)
    admin_client.post(
        "/api/v1/questions",
        json={**QUESTION, "text": "Other", "category": "Warm-up", "difficulty": "Easy"},
    )
    by_category = admin_client.get("/api/v1/questions", params={"category": "Warm-up"}).json()
    assert [q["text"] for q in by_category["items"]] == ["Other"]
    by_difficulty = admin_client.get("/api/v1/questions", params={"difficulty": "Medium"}).json()
    assert [q["text"] for q in by_difficulty["items"]] == [QUESTION["text"]]


def test_filter_by_yoe_returns_only_questions_that_cover_it(admin_client):
    admin_client.post("/api/v1/questions", json=QUESTION)  # covers 1..5
    inside = admin_client.get("/api/v1/questions", params={"yoe": 3}).json()
    outside = admin_client.get("/api/v1/questions", params={"yoe": 8}).json()
    assert inside["total"] == 1
    assert outside["total"] == 0


def test_search_matches_part_of_the_text(admin_client):
    admin_client.post("/api/v1/questions", json=QUESTION)
    admin_client.post("/api/v1/questions", json={**QUESTION, "text": "What is a join?"})
    found = admin_client.get("/api/v1/questions", params={"search": "join"}).json()
    assert [q["text"] for q in found["items"]] == ["What is a join?"]


def test_list_is_paginated(admin_client):
    for i in range(3):
        admin_client.post("/api/v1/questions", json={**QUESTION, "text": f"Question {i}"})
    page = admin_client.get("/api/v1/questions", params={"page": 2, "page_size": 2}).json()
    assert page["total"] == 3
    assert len(page["items"]) == 1