"""High-level orchestrator tying extraction, ingestion, planning, AI study bundles, and alerts together."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Literal

from .config import AgentConfig
from .extractor import GarpRaiExtractor, LocalMaterialsIngestor
from .models import CurriculumSnapshot, DailyPlanEntry, MaterialsIndex, StudyBundle, StudyUnit
from .notifier import AlertNotifier
from .planner import StudyPlanner
from .study_ai import StudyMaterialAI


class GarpRaiAgent:
    """Facade orchestrating all GARP RAI study agent workflows."""

    def __init__(self, config: AgentConfig | None = None) -> None:
        self.config = config or AgentConfig()
        self.config.ensure_dirs()
        self.extractor = GarpRaiExtractor(self.config)
        self.ingestor = LocalMaterialsIngestor(self.config)
        self.planner = StudyPlanner(self.config)
        self.study_ai = StudyMaterialAI(self.config, self.ingestor)
        self.notifier = AlertNotifier(self.config)

    def sync_curriculum(self, force_refresh: bool = True) -> CurriculumSnapshot:
        return self.extractor.get_or_extract(force_refresh=force_refresh)

    def ingest_materials(self, extra_paths: list[Path] | None = None) -> MaterialsIndex:
        snapshot = self.extractor.get_or_extract(force_refresh=False)
        return self.ingestor.ingest(snapshot, extra_paths=extra_paths)

    def build_or_refresh_plan(
        self,
        start_date: date | None = None,
        exam_date: date | None = None,
        daily_minutes: int | None = None,
        preserve_completed: bool = True,
    ) -> list[DailyPlanEntry]:
        snapshot = self.extractor.get_or_extract(force_refresh=False)
        return self.planner.generate_plan(
            snapshot=snapshot,
            start_date=start_date,
            exam_date=exam_date,
            daily_minutes=daily_minutes,
            preserve_completed=preserve_completed,
        )

    def ensure_initialized(self) -> tuple[CurriculumSnapshot, DailyPlanEntry]:
        snapshot = self.extractor.get_or_extract(force_refresh=False)
        if not self.planner.has_plan():
            self.planner.generate_plan(snapshot)
        entry = self.planner.get_entry_for_date()
        if entry is None:
            entries = self.planner.generate_plan(snapshot)
            entry = entries[0]
        return snapshot, entry

    def get_unit_for_entry(self, snapshot: CurriculumSnapshot, entry: DailyPlanEntry) -> StudyUnit:
        for unit in snapshot.units:
            if unit.unit_id == entry.unit_id:
                return unit
        return snapshot.units[0]

    def get_today_bundle(self, target_date: date | None = None) -> tuple[DailyPlanEntry, StudyBundle]:
        snapshot, default_entry = self.ensure_initialized()
        entry = self.planner.get_entry_for_date(target_date) if target_date else default_entry
        assert entry is not None
        unit = self.get_unit_for_entry(snapshot, entry)
        bundle = self.study_ai.generate_bundle(unit, entry)
        return entry, bundle

    def trigger_alert(
        self,
        slot: Literal["morning", "afternoon", "evening"],
        send_toast: bool = True,
        target_date: date | None = None,
    ) -> dict[str, object]:
        entry, bundle = self.get_today_bundle(target_date=target_date)
        progress = self.planner.get_progress_summary()
        digest_path, toast_ok, toast_title, toast_body = self.notifier.dispatch_alert(
            slot_name=slot,
            entry=entry,
            bundle=bundle,
            progress=progress,
            send_toast=send_toast,
        )
        self.planner.log_alert(
            study_date=entry.study_date,
            slot=slot,
            title=toast_title,
            digest_path=digest_path,
            toast_sent=toast_ok,
        )
        return {
            "slot": slot,
            "study_date": entry.study_date,
            "day_number": entry.day_number,
            "topic_title": entry.topic_title,
            "digest_path": str(digest_path),
            "toast_sent": toast_ok,
            "toast_title": toast_title,
            "toast_body": toast_body,
        }

    def mark_completed(
        self,
        study_date: str | None = None,
        status: Literal["completed", "skipped", "in_progress"] = "completed",
        notes: str | None = None,
    ) -> DailyPlanEntry | None:
        self.ensure_initialized()
        target = study_date or datetime.now(self.config.tz).date().isoformat()
        return self.planner.mark_status(target, status=status, notes=notes)
