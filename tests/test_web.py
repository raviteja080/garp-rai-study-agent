"""FastAPI web endpoint tests for the browser-based GARP RAI agent."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from garp_rai_agent.agent import GarpRaiAgent
from garp_rai_agent.config import AgentConfig
from garp_rai_agent.web import create_app
from test_planner_and_alerts import _sample_snapshot


def test_web_api_end_to_end(tmp_path: Path) -> None:
    cfg = AgentConfig(project_root=tmp_path, target_exam_date="2027-02-10")
    agent = GarpRaiAgent(cfg)
    agent.extractor.save_snapshot(_sample_snapshot())
    agent.build_or_refresh_plan()

    client = TestClient(create_app(cfg))

    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "GARP Risk & AI" in r_home.text

    r_today = client.get("/api/today")
    assert r_today.status_code == 200
    payload = r_today.json()
    assert payload["bundle"]["quiz_questions"]
    assert payload["bundle"]["flashcards"]

    # Upload a study note via browser upload endpoint
    r_upload = client.post(
        "/api/upload",
        files={"file": ("my_rai_notes.md", b"Learning Objective: Explain RAG and GenAI hallucinations.", "text/markdown")},
    )
    assert r_upload.status_code == 200
    assert r_upload.json()["uploaded"] == "my_rai_notes.md"

    # Ask AI tutor
    r_chat = client.post("/api/chat", json={"question": "What are the main risks here?"})
    assert r_chat.status_code == 200
    assert "answer" in r_chat.json()

    # Submit a quiz answer
    q = payload["bundle"]["quiz_questions"][0]
    r_quiz = client.post(
        "/api/quiz/answer",
        json={
            "study_date": payload["entry"]["study_date"],
            "unit_id": q["unit_id"],
            "question": q["question"],
            "selected_index": q["correct_index"],
            "correct_index": q["correct_index"],
        },
    )
    assert r_quiz.status_code == 200
    assert r_quiz.json()["is_correct"] is True

    # Download 3x/day ICS calendar alerts
    r_ics = client.get("/api/alerts/ics")
    assert r_ics.status_code == 200
    assert "BEGIN:VCALENDAR" in r_ics.text
    assert r_ics.text.count("BEGIN:VEVENT") == 3

    # Verify 2027 FRM Part I and Part II built-in tracks work zero-download
    for prog, expected_modules in (("frm-part1", 4), ("frm-part2", 6)):
        r_cur = client.get(f"/api/curriculum?program={prog}")
        assert r_cur.status_code == 200
        assert len(r_cur.json()["modules"]) == expected_modules

        r_frm_today = client.get(f"/api/today?program={prog}")
        assert r_frm_today.status_code == 200
        frm_bundle = r_frm_today.json()["bundle"]
        assert frm_bundle["study_links"]
        assert frm_bundle["youtube_links"]
        assert frm_bundle["quiz_questions"]
