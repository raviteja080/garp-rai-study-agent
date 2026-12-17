"""Unit tests for the adaptive daily planner, AI study synthesizer, and alert dispatcher."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from garp_rai_agent.agent import GarpRaiAgent
from garp_rai_agent.config import AgentConfig
from garp_rai_agent.models import CurriculumModule, CurriculumSnapshot, ExamLogistics, StudyUnit


def _sample_snapshot() -> CurriculumSnapshot:
    mods = [
        CurriculumModule(
            module_id="ai-and-risk-intro-and-overview",
            order_index=1,
            title="AI and Risk: Intro and Overview",
            description="Intro module",
        ),
        CurriculumModule(
            module_id="tools-and-techniques",
            order_index=2,
            title="Tools and Techniques",
            description="Tech module",
            chapters=["Unsupervised learning", "GenAI and LLMs"],
        ),
        CurriculumModule(
            module_id="data-and-ai-model-governance",
            order_index=3,
            title="Data and AI Model Governance",
            description="Governance module",
        ),
    ]
    units = [
        StudyUnit(
            unit_id="u01-history",
            module_id=mods[0].module_id,
            module_title=mods[0].title,
            order_index=1,
            title="History and Evolution of Artificial Intelligence",
            summary="Symbolic AI vs modern ML.",
            key_concepts=["Symbolic AI", "Deep Learning"],
            estimated_hours=2.0,
        ),
        StudyUnit(
            unit_id="u02-unsupervised",
            module_id=mods[1].module_id,
            module_title=mods[1].title,
            order_index=2,
            title="Unsupervised learning",
            summary="K-means, PCA, anomaly detection.",
            key_concepts=["K-means", "PCA"],
            estimated_hours=2.5,
        ),
        StudyUnit(
            unit_id="u03-genai",
            module_id=mods[1].module_id,
            module_title=mods[1].title,
            order_index=3,
            title="GenAI and LLMs",
            summary="Transformers, RAG, hallucinations.",
            key_concepts=["Transformers", "RAG"],
            estimated_hours=3.0,
        ),
        StudyUnit(
            unit_id="u04-governance",
            module_id=mods[2].module_id,
            module_title=mods[2].title,
            order_index=4,
            title="AI/ML Model Risk Management & Validation Lifecycle",
            summary="End-to-end model governance.",
            key_concepts=["Independent validation", "Drift"],
            estimated_hours=3.0,
        ),
    ]
    return CurriculumSnapshot(
        source_urls=["https://www.garp.org/rai"],
        extracted_at="2026-12-17T08:30:00+05:30",
        modules=mods,
        units=units,
        exam_logistics=ExamLogistics(),
    )


def test_planner_generates_and_preserves_completion(tmp_path: Path) -> None:
    cfg = AgentConfig(project_root=tmp_path, target_exam_date="2027-01-31")
    agent = GarpRaiAgent(cfg)
    snapshot = _sample_snapshot()
    agent.extractor.save_snapshot(snapshot)

    entries = agent.build_or_refresh_plan(
        start_date=date(2026, 12, 17),
        exam_date=date(2027, 1, 31),
        daily_minutes=75,
    )
    assert len(entries) == 45  # Dec 17 .. Jan 30 inclusive
    assert entries[0].study_date == "2026-12-17"
    assert entries[-1].phase == "Exam Taper"
    assert any(e.session_type == "mock_exam" for e in entries)

    agent.mark_completed(study_date="2026-12-17", notes="Solid start")
    # Re-plan and confirm completed state is preserved
    agent.build_or_refresh_plan(start_date=date(2026, 12, 17), exam_date=date(2027, 1, 31))
    day1 = agent.planner.get_entry_for_date(date(2026, 12, 17))
    assert day1 is not None
    assert day1.status == "completed"
    assert day1.notes == "Solid start"


def test_three_daily_alerts_and_quiz_tracking(tmp_path: Path) -> None:
    cfg = AgentConfig(project_root=tmp_path, target_exam_date="2027-01-15")
    agent = GarpRaiAgent(cfg)
    agent.extractor.save_snapshot(_sample_snapshot())
    agent.build_or_refresh_plan(start_date=date(2026, 12, 17), exam_date=date(2027, 1, 15))

    for slot in ("morning", "afternoon", "evening"):
        res = agent.trigger_alert(slot=slot, send_toast=False, target_date=date(2026, 12, 17))
        digest_file = Path(res["digest_path"])
        assert digest_file.exists()
        content = digest_file.read_text(encoding="utf-8")
        assert len(content) > 100

    entry, bundle = agent.get_today_bundle(target_date=date(2026, 12, 17))
    assert len(bundle.quiz_questions) >= 2
    assert len(bundle.flashcards) >= 3

    q = bundle.quiz_questions[0]
    ok = agent.planner.record_quiz_attempt(
        study_date=entry.study_date,
        unit_id=q.unit_id,
        question=q.question,
        selected_index=q.correct_index,
        correct_index=q.correct_index,
    )
    assert ok is True
    progress = agent.planner.get_progress_summary()
    assert progress["quiz_attempts"] == 1
    assert progress["quiz_accuracy_pct"] == 100.0
