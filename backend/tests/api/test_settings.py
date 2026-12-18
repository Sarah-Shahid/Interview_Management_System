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
