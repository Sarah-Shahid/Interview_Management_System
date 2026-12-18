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


def test_interviewer_can_create_a_question(interviewer_client):
    response = interviewer_client.post("/api/v1/questions", json=QUESTION)
    assert response.status_code == 201, response.text
    assert response.json()["tags"] == ["Python"]


def test_rejects_min_yoe_greater_than_max_yoe(interviewer_client):
    bad = {**QUESTION, "min_yoe": 6, "max_yoe": 2}
    response = interviewer_client.post("/api/v1/questions", json=bad)
    assert response.status_code == 422


def test_only_admin_can_update_a_question(interviewer_client):
    created = interviewer_client.post("/api/v1/questions", json=QUESTION).json()
    response = interviewer_client.patch(
        f"/api/v1/questions/{created['id']}", json={"active": False}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_admin_can_deactivate_a_question(admin_client):
    created = admin_client.post("/api/v1/questions", json=QUESTION).json()
    response = admin_client.patch(f"/api/v1/questions/{created['id']}", json={"active": False})
    assert response.status_code == 200
    assert response.json()["active"] is False


def test_filter_by_tag(admin_client):
    admin_client.post("/api/v1/questions", json=QUESTION)
    admin_client.post("/api/v1/questions", json={**QUESTION, "text": "Other", "tags": ["SQL"]})
    response = admin_client.get("/api/v1/questions", params={"tag": "python"})
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["tags"] == ["Python"]


def test_csv_import_accepts_valid_rows_and_reports_bad_ones(admin_client):
    csv_content = (
        "text,category,difficulty,min_yoe,max_yoe,tags,expected_points,follow_ups,estimated_minutes\n"
        "What is a list comprehension?,Warm-up,Easy,0,3,Python,Concise loops,,5\n"
        "Bad row,Warm-up,Easy,5,1,Python,,,5\n"
    )
    files = {"file": ("questions.csv", csv_content.encode(), "text/csv")}
    response = admin_client.post("/api/v1/questions/import", files=files)
    assert response.status_code == 200
    body = response.json()
    assert body["imported"] == 1
    assert len(body["rejected"]) == 1
    assert body["rejected"][0]["row"] == 2
