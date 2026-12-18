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
