"""Pydantic data models for the GARP RAI Study Agent."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class StudyUnit(BaseModel):
    """Granular schedulable unit (chapter or sub-topic) within a curriculum module."""

    unit_id: str
    module_id: str
    module_title: str
    order_index: int
    title: str
    summary: str
    key_concepts: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    estimated_hours: float = 2.0
    is_optional: bool = False


class CurriculumModule(BaseModel):
    """Top-level GARP RAI curriculum module."""

    module_id: str
    order_index: int
    title: str
    description: str
    chapters: list[str] = Field(default_factory=list)
    is_optional: bool = False
    exam_focus_weight: float = 0.20


class ExamLogistics(BaseModel):
    """Extracted GARP RAI exam structure and upcoming 2027 dates."""

    question_count: int = 80
    duration_hours: float = 4.0
    scoring_format: str = "Pass/Fail with quartile performance breakdown"
    windows: list[dict[str, str]] = Field(default_factory=list)
    study_resources: list[dict[str, str]] = Field(default_factory=list)
    faqs: list[dict[str, str]] = Field(default_factory=list)


class CurriculumSnapshot(BaseModel):
    """Full extracted GARP RAI curriculum and metadata."""

    source_urls: list[str]
    extracted_at: str
    program_name: str = "GARP Risk and AI (RAI) Certificate"
    modules: list[CurriculumModule]
    units: list[StudyUnit]
    exam_logistics: ExamLogistics


class MaterialChunk(BaseModel):
    """Indexed chunk extracted from local PDF, Markdown, or text study materials."""

    chunk_id: str
    source_file: str
    page_number: int | None = None
    matched_module_id: str | None = None
    matched_unit_id: str | None = None
    text: str
    learning_objectives_found: list[str] = Field(default_factory=list)


class MaterialsIndex(BaseModel):
    """Index of all locally ingested study materials."""

    updated_at: str
    files: dict[str, str] = Field(default_factory=dict)  # filename -> sha256
    chunks: list[MaterialChunk] = Field(default_factory=list)


class DailyPlanEntry(BaseModel):
    """A single day's scheduled study assignment."""

    day_number: int
    study_date: str  # YYYY-MM-DD
    phase: Literal["Foundation", "Deep Dive", "Governance & Risk", "Case Studies", "Review & Mock Exams", "Exam Taper"]
    session_type: Literal["learn", "review", "mock_exam", "rest_or_catchup"]
    unit_id: str
    module_id: str
    module_title: str
    topic_title: str
    planned_minutes: int
    focus_prompt: str
    status: Literal["pending", "in_progress", "completed", "skipped"] = "pending"
    completed_at: str | None = None
    notes: str | None = None


class QuizQuestion(BaseModel):
    """Exam-style multiple-choice practice question."""

    question: str
    options: list[str]
    correct_index: int
    explanation: str
    unit_id: str


class Flashcard(BaseModel):
    """Spaced-repetition active-recall flashcard."""

    front: str
    back: str
    unit_id: str


class ResourceLink(BaseModel):
    """Curated external study material or YouTube explainer link."""

    title: str
    url: str
    kind: Literal["official", "framework", "youtube"]


class StudyBundle(BaseModel):
    """AI-synthesized or curated study guide for a daily study unit."""

    unit_id: str
    topic_title: str
    module_title: str
    generated_by: str
    executive_summary: str
    learning_objectives: list[str]
    key_concepts: list[str]
    risk_implications: str
    material_excerpts: list[str] = Field(default_factory=list)
    study_links: list[ResourceLink] = Field(default_factory=list)
    youtube_links: list[ResourceLink] = Field(default_factory=list)
    quiz_questions: list[QuizQuestion] = Field(default_factory=list)
    flashcards: list[Flashcard] = Field(default_factory=list)
