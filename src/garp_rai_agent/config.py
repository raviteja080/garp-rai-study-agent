"""Configuration and path management for the GARP RAI Study Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv


def _find_project_root() -> Path:
    """Resolve the garp_rai_agent project root directory."""
    env_root = os.getenv("GARP_RAI_HOME")
    if env_root:
        return Path(env_root).expanduser().resolve()
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class AlertSlotConfig:
    """Definition for one of the thrice-daily study alert slots."""

    slot: str
    hour: int
    minute: int
    title: str
    purpose: str


@dataclass
class AgentConfig:
    """Runtime settings for curriculum extraction, planning, AI synthesis, and alerts."""

    project_root: Path = field(default_factory=_find_project_root)
    timezone_name: str = field(default="Asia/Kolkata")
    exam_window_label: str = field(default="April 2027")
    target_exam_date: str = field(default="2027-04-03")
    daily_study_minutes: int = field(default=30)
    base_url: str = field(default="https://www.garp.org/rai")

    alert_slots: tuple[AlertSlotConfig, ...] = (
        AlertSlotConfig(
            slot="morning",
            hour=8,
            minute=30,
            title="Morning Study Brief",
            purpose="Deliver today's curriculum module, learning objectives, and study plan.",
        ),
        AlertSlotConfig(
            slot="afternoon",
            hour=13,
            minute=30,
            title="Afternoon Active-Recall Quiz",
            purpose="Send 3 exam-style MCQs and a mid-day progress nudge.",
        ),
        AlertSlotConfig(
            slot="evening",
            hour=20,
            minute=30,
            title="Evening Recap & Flashcards",
            purpose="Deliver spaced-repetition flashcards and evening completion check-in.",
        ),
    )

    def __post_init__(self) -> None:
        load_dotenv(self.project_root / ".env", override=False)
        self.timezone_name = os.getenv("GARP_RAI_TIMEZONE", self.timezone_name)
        self.target_exam_date = os.getenv("GARP_RAI_EXAM_DATE", self.target_exam_date)
        mins = os.getenv("GARP_RAI_DAILY_MINUTES")
        if mins and mins.isdigit():
            self.daily_study_minutes = int(mins)

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone_name)

    @property
    def data_dir(self) -> Path:
        return self.project_root / "data"

    @property
    def materials_dir(self) -> Path:
        return self.project_root / "materials"

    @property
    def digests_dir(self) -> Path:
        return self.data_dir / "daily_digests"

    @property
    def curriculum_path(self) -> Path:
        return self.data_dir / "curriculum.json"

    @property
    def materials_index_path(self) -> Path:
        return self.data_dir / "materials_index.json"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "planner.db"

    def ensure_dirs(self) -> None:
        """Create required runtime directories if missing."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.materials_dir.mkdir(parents=True, exist_ok=True)
        self.digests_dir.mkdir(parents=True, exist_ok=True)

    def get_slot(self, slot_name: str) -> AlertSlotConfig:
        """Look up configuration for morning, afternoon, or evening alert."""
        normalized = slot_name.strip().lower()
        for slot in self.alert_slots:
            if slot.slot == normalized:
                return slot
        raise ValueError(f"Unknown alert slot '{slot_name}'. Expected one of: morning, afternoon, evening.")
