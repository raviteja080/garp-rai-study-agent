"""Adaptive daily study planner and SQLite progress tracker for GARP RAI."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal

from .config import AgentConfig
from .models import CurriculumSnapshot, DailyPlanEntry, StudyUnit

PhaseName = Literal[
    "Foundation",
    "Deep Dive",
    "Governance & Risk",
    "Case Studies",
    "Review & Mock Exams",
    "Exam Taper",
]


def _phase_for_module(module_id: str, is_optional: bool) -> PhaseName:
    if is_optional or "case-studies" in module_id:
        return "Case Studies"
    if "intro" in module_id or "foundations" in module_id:
        return "Foundation"
    if any(k in module_id for k in ("tools", "quantitative", "financial-markets", "valuation", "market-risk", "credit-risk")):
        return "Deep Dive"
    return "Governance & Risk"


class StudyPlanner:
    """Generates and persists a day-by-day study schedule toward the April 2027 RAI exam."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self.config.ensure_dirs()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.config.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS daily_plan (
                    day_number INTEGER PRIMARY KEY,
                    study_date TEXT UNIQUE NOT NULL,
                    phase TEXT NOT NULL,
                    session_type TEXT NOT NULL,
                    unit_id TEXT NOT NULL,
                    module_id TEXT NOT NULL,
                    module_title TEXT NOT NULL,
                    topic_title TEXT NOT NULL,
                    planned_minutes INTEGER NOT NULL,
                    focus_prompt TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    completed_at TEXT,
                    notes TEXT
                );

                CREATE TABLE IF NOT EXISTS quiz_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    attempted_at TEXT NOT NULL,
                    study_date TEXT NOT NULL,
                    unit_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    selected_index INTEGER NOT NULL,
                    correct_index INTEGER NOT NULL,
                    is_correct INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS alert_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sent_at TEXT NOT NULL,
                    study_date TEXT NOT NULL,
                    slot TEXT NOT NULL,
                    title TEXT NOT NULL,
                    digest_path TEXT NOT NULL,
                    toast_sent INTEGER NOT NULL DEFAULT 0
                );
                """
            )

    def generate_plan(
        self,
        snapshot: CurriculumSnapshot,
        start_date: date | None = None,
        exam_date: date | None = None,
        daily_minutes: int | None = None,
        preserve_completed: bool = True,
    ) -> list[DailyPlanEntry]:
        """Build a paced daily schedule from start_date through the day before exam_date."""
        today = start_date or datetime.now(self.config.tz).date()
        target_exam = exam_date or date.fromisoformat(self.config.target_exam_date)
        mins_per_day = daily_minutes or self.config.daily_study_minutes

        last_study_day = target_exam - timedelta(days=1)
        total_days = max(14, (last_study_day - today).days + 1)

        completed_by_date: dict[str, tuple[str, str | None, str | None]] = {}
        if preserve_completed:
            with self._connect() as conn:
                for row in conn.execute("SELECT study_date, status, completed_at, notes FROM daily_plan"):
                    if row["status"] in ("completed", "skipped", "in_progress"):
                        completed_by_date[row["study_date"]] = (
                            row["status"],
                            row["completed_at"],
                            row["notes"],
                        )

        taper_days = min(3, max(1, total_days // 25))
        review_days = max(3, int(total_days * 0.22))
        learning_budget_days = max(len(snapshot.units), total_days - taper_days - review_days)

        # Allocate days per StudyUnit proportional to estimated_hours, inserting weekly review days.
        core_and_optional = snapshot.units
        raw_weights = [max(1.0, u.estimated_hours) for u in core_and_optional]
        total_weight = sum(raw_weights)

        # Reserve ~1 review/catchup slot every 7 days inside learning_budget_days
        weekly_reviews = learning_budget_days // 7
        pure_learn_days = max(len(core_and_optional), learning_budget_days - weekly_reviews)

        # Compute integer day counts per unit (at least 1 day each when pure_learn_days >= num units)
        allocations = [1] * len(core_and_optional)
        remaining = max(0, pure_learn_days - len(core_and_optional))
        if remaining > 0 and total_weight > 0:
            extras = [int(remaining * (w / total_weight)) for w in raw_weights]
            allocations = [a + e for a, e in zip(allocations, extras)]
            leftover = remaining - sum(extras)
            # Distribute remainder to highest-hour units
            order_by_weight = sorted(range(len(raw_weights)), key=lambda i: raw_weights[i], reverse=True)
            for idx in order_by_weight[:leftover]:
                allocations[idx] += 1

        entries: list[DailyPlanEntry] = []
        day_idx = 0
        learn_day_counter = 0

        def _append_day(
            phase: PhaseName,
            session_type: Literal["learn", "review", "mock_exam", "rest_or_catchup"],
            unit: StudyUnit,
            topic_title: str,
            focus_prompt: str,
        ) -> None:
            nonlocal day_idx
            if day_idx >= total_days:
                return
            d_str = (today + timedelta(days=day_idx)).isoformat()
            prev_status, prev_completed, prev_notes = completed_by_date.get(d_str, ("pending", None, None))
            entries.append(
                DailyPlanEntry(
                    day_number=day_idx + 1,
                    study_date=d_str,
                    phase=phase,
                    session_type=session_type,
                    unit_id=unit.unit_id,
                    module_id=unit.module_id,
                    module_title=unit.module_title,
                    topic_title=topic_title,
                    planned_minutes=mins_per_day,
                    focus_prompt=focus_prompt,
                    status=prev_status,  # type: ignore[arg-type]
                    completed_at=prev_completed,
                    notes=prev_notes,
                )
            )
            day_idx += 1

        # 1. Learning + weekly spaced-repetition consolidation
        recent_units: list[StudyUnit] = []
        for unit, num_days in zip(core_and_optional, allocations):
            phase = _phase_for_module(unit.module_id, unit.is_optional)
            for part in range(1, num_days + 1):
                if day_idx >= total_days - taper_days - review_days:
                    break
                if num_days == 1:
                    focus = f"Read & synthesize core concepts, risk drivers, and 3 practice MCQs for {unit.title}."
                    title = unit.title
                elif part == 1:
                    focus = f"Part {part}/{num_days}: Foundations, definitions, and core mechanics of {unit.title}."
                    title = f"{unit.title} (Foundations)"
                elif part == num_days:
                    focus = f"Part {part}/{num_days}: Risk implications, edge cases, and exam-style recall for {unit.title}."
                    title = f"{unit.title} (Risks & Practice)"
                else:
                    focus = f"Part {part}/{num_days}: Applied methods, trade-offs, and worked examples for {unit.title}."
                    title = f"{unit.title} (Applied Deep Dive)"

                _append_day(phase, "learn", unit, title, focus)
                learn_day_counter += 1
                if unit not in recent_units:
                    recent_units.append(unit)

                if learn_day_counter % 6 == 0 and day_idx < total_days - taper_days - review_days:
                    recap_names = ", ".join(u.title for u in recent_units[-3:])
                    _append_day(
                        phase,
                        "review",
                        unit,
                        f"Weekly Spaced-Repetition Review: {unit.module_title}",
                        f"Active recall flashcards & error log review across: {recap_names}.",
                    )

        # 2. Review & Mock Exam phase
        core_units = [u for u in core_and_optional if not u.is_optional] or core_and_optional
        rem_review_slots = max(0, (total_days - taper_days) - day_idx)
        for r_idx in range(rem_review_slots):
            target_unit = core_units[r_idx % len(core_units)]
            is_mock = (r_idx % 4 == 3)
            if is_mock:
                _append_day(
                    "Review & Mock Exams",
                    "mock_exam",
                    target_unit,
                    f"Simulated 80-MCQ Timed Practice Block ({target_unit.module_title})",
                    "Complete timed exam-style question set (pace: 3 min/question max) and log weak areas.",
                )
            else:
                _append_day(
                    "Review & Mock Exams",
                    "review",
                    target_unit,
                    f"Cumulative Review: {target_unit.title}",
                    f"Review high-yield risk controls, equations/metrics, and missed questions for {target_unit.title}.",
                )

        # 3. Exam Taper phase
        taper_titles = [
            "High-Yield Formulas, Metrics & Fairness Trade-Offs Flashcards",
            "Global AI Governance & Model Lifecycle Checklist Review",
            "Light Final Confidence Check & Exam Logistics Readiness",
        ]
        while day_idx < total_days:
            t_pos = day_idx - (total_days - taper_days)
            t_unit = core_units[t_pos % len(core_units)]
            t_title = taper_titles[min(t_pos, len(taper_titles) - 1)]
            _append_day(
                "Exam Taper",
                "rest_or_catchup",
                t_unit,
                t_title,
                "Light spaced-repetition review only. Protect sleep and verify Pearson VUE / ID logistics.",
            )

        self._save_plan(entries)
        return entries

    def _save_plan(self, entries: list[DailyPlanEntry]) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM daily_plan")
            conn.executemany(
                """
                INSERT INTO daily_plan (
                    day_number, study_date, phase, session_type, unit_id, module_id,
                    module_title, topic_title, planned_minutes, focus_prompt,
                    status, completed_at, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        e.day_number,
                        e.study_date,
                        e.phase,
                        e.session_type,
                        e.unit_id,
                        e.module_id,
                        e.module_title,
                        e.topic_title,
                        e.planned_minutes,
                        e.focus_prompt,
                        e.status,
                        e.completed_at,
                        e.notes,
                    )
                    for e in entries
                ],
            )

    def has_plan(self) -> bool:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM daily_plan").fetchone()
            return bool(row and row["cnt"] > 0)

    def list_entries(self, limit: int | None = None, from_date: str | None = None) -> list[DailyPlanEntry]:
        query = "SELECT * FROM daily_plan"
        params: list[object] = []
        if from_date:
            query += " WHERE study_date >= ?"
            params.append(from_date)
        query += " ORDER BY day_number ASC"
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [DailyPlanEntry(**dict(r)) for r in rows]

    def get_entry_for_date(self, target_date: date | None = None) -> DailyPlanEntry | None:
        d = (target_date or datetime.now(self.config.tz).date()).isoformat()
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM daily_plan WHERE study_date = ?", (d,)).fetchone()
            if row:
                return DailyPlanEntry(**dict(row))
            # Fallback to earliest pending day if exact date is past or before plan bounds
            row = conn.execute(
                "SELECT * FROM daily_plan WHERE status = 'pending' ORDER BY day_number ASC LIMIT 1"
            ).fetchone()
            return DailyPlanEntry(**dict(row)) if row else None

    def mark_status(
        self,
        study_date: str,
        status: Literal["pending", "in_progress", "completed", "skipped"],
        notes: str | None = None,
    ) -> DailyPlanEntry | None:
        completed_at = datetime.now(self.config.tz).isoformat() if status == "completed" else None
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE daily_plan
                SET status = ?, completed_at = COALESCE(?, completed_at), notes = COALESCE(?, notes)
                WHERE study_date = ?
                """,
                (status, completed_at, notes, study_date),
            )
            row = conn.execute("SELECT * FROM daily_plan WHERE study_date = ?", (study_date,)).fetchone()
        return DailyPlanEntry(**dict(row)) if row else None

    def record_quiz_attempt(
        self,
        study_date: str,
        unit_id: str,
        question: str,
        selected_index: int,
        correct_index: int,
    ) -> bool:
        is_correct = int(selected_index == correct_index)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO quiz_attempts (
                    attempted_at, study_date, unit_id, question, selected_index, correct_index, is_correct
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(self.config.tz).isoformat(),
                    study_date,
                    unit_id,
                    question,
                    selected_index,
                    correct_index,
                    is_correct,
                ),
            )
        return bool(is_correct)

    def log_alert(self, study_date: str, slot: str, title: str, digest_path: Path, toast_sent: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO alert_logs (sent_at, study_date, slot, title, digest_path, toast_sent)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(self.config.tz).isoformat(),
                    study_date,
                    slot,
                    title,
                    str(digest_path),
                    int(toast_sent),
                ),
            )

    def get_progress_summary(self) -> dict[str, object]:
        today = datetime.now(self.config.tz).date()
        exam = date.fromisoformat(self.config.target_exam_date)
        with self._connect() as conn:
            counts = dict(
                conn.execute(
                    """
                    SELECT
                        COUNT(*) AS total_days,
                        SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed_days,
                        SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) AS in_progress_days,
                        SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END) AS skipped_days
                    FROM daily_plan
                    """
                ).fetchone()
            )
            quiz_row = conn.execute(
                """
                SELECT COUNT(*) AS attempts, COALESCE(SUM(is_correct), 0) AS correct
                FROM quiz_attempts
                """
            ).fetchone()
            alerts_today = conn.execute(
                "SELECT slot FROM alert_logs WHERE study_date = ? ORDER BY id ASC",
                (today.isoformat(),),
            ).fetchall()

        total = counts.get("total_days") or 0
        completed = counts.get("completed_days") or 0
        attempts = quiz_row["attempts"] if quiz_row else 0
        correct = quiz_row["correct"] if quiz_row else 0

        return {
            "today": today.isoformat(),
            "target_exam_date": exam.isoformat(),
            "days_until_exam": max(0, (exam - today).days),
            "total_planned_days": total,
            "completed_days": completed,
            "completion_pct": round((completed / total) * 100, 1) if total else 0.0,
            "quiz_attempts": attempts,
            "quiz_accuracy_pct": round((correct / attempts) * 100, 1) if attempts else None,
            "alerts_sent_today": [r["slot"] for r in alerts_today],
        }
