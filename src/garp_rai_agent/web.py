"""FastAPI web server and browser-based GARP RAI AI Study Agent."""

from __future__ import annotations

import os
from datetime import date, datetime
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

from .agent import GarpRaiAgent
from .config import AgentConfig

STATIC_DIR = Path(__file__).resolve().parent / "static"


class PlanRequest(BaseModel):
    daily_minutes: int = 60
    exam_date: str = "2027-04-03"
    start_date: str | None = None


class StatusUpdateRequest(BaseModel):
    status: Literal["pending", "in_progress", "completed", "skipped"] = "completed"
    notes: str | None = None


class QuizAnswerRequest(BaseModel):
    study_date: str
    unit_id: str
    question: str
    selected_index: int
    correct_index: int


class ChatRequest(BaseModel):
    question: str
    study_date: str | None = None
    gemini_api_key: str | None = None


class AlertTriggerRequest(BaseModel):
    slot: Literal["morning", "afternoon", "evening"]
    send_toast: bool = False
    study_date: str | None = None


def create_app(config: AgentConfig | None = None) -> FastAPI:
    """Create the FastAPI application serving the browser UI and JSON API."""
    cfg = config or AgentConfig()
    agent = GarpRaiAgent(cfg)

    app = FastAPI(
        title="GARP RAI Study Agent",
        description="Browser-based AI agent for GARP Risk and AI (RAI) curriculum extraction, daily planning, and 3x/day alerts.",
        version="0.2.0",
    )

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/status")
    def get_status() -> dict[str, object]:
        snapshot, today_entry = agent.ensure_initialized()
        progress = agent.planner.get_progress_summary()
        index = agent.ingestor.load_index()
        return {
            "progress": progress,
            "today_entry": today_entry.model_dump(),
            "curriculum_extracted_at": snapshot.extracted_at,
            "module_count": len(snapshot.modules),
            "unit_count": len(snapshot.units),
            "uploaded_files": list(index.files.keys()) if index else [],
            "chunk_count": len(index.chunks) if index else 0,
            "alert_slots": [
                {
                    "slot": s.slot,
                    "time": f"{s.hour:02d}:{s.minute:02d}",
                    "title": s.title,
                    "purpose": s.purpose,
                }
                for s in cfg.alert_slots
            ],
        }

    @app.post("/api/sync")
    def sync_curriculum() -> dict[str, object]:
        snapshot = agent.sync_curriculum(force_refresh=True)
        return {
            "extracted_at": snapshot.extracted_at,
            "modules": len(snapshot.modules),
            "units": len(snapshot.units),
            "snapshot": snapshot.model_dump(),
        }

    @app.get("/api/curriculum")
    def get_curriculum() -> dict[str, object]:
        snapshot, _ = agent.ensure_initialized()
        return snapshot.model_dump()

    @app.get("/api/materials")
    def list_materials() -> dict[str, object]:
        cfg.ensure_dirs()
        index = agent.ingestor.load_index()
        files = [p.name for p in sorted(cfg.materials_dir.iterdir()) if p.is_file() and p.name.lower() != "readme.md"]
        return {
            "files_on_disk": files,
            "indexed_files": index.files if index else {},
            "chunk_count": len(index.chunks) if index else 0,
            "updated_at": index.updated_at if index else None,
        }

    @app.post("/api/upload")
    async def upload_material(file: UploadFile = File(...)) -> dict[str, object]:
        cfg.ensure_dirs()
        if not file.filename:
            raise HTTPException(status_code=400, detail="Missing filename.")
        safe_name = Path(file.filename).name
        ext = Path(safe_name).suffix.lower()
        if ext not in {".pdf", ".md", ".txt"}:
            raise HTTPException(status_code=400, detail="Supported formats: .pdf, .md, .txt")
        dest = cfg.materials_dir / safe_name
        content = await file.read()
        dest.write_bytes(content)
        index = agent.ingest_materials()
        return {
            "uploaded": safe_name,
            "bytes": len(content),
            "total_files": len(index.files),
            "total_chunks": len(index.chunks),
        }

    @app.post("/api/ingest")
    def reindex_materials() -> dict[str, object]:
        index = agent.ingest_materials()
        return {"total_files": len(index.files), "total_chunks": len(index.chunks)}

    @app.get("/api/plan")
    def get_plan(
        phase: str | None = Query(None),
        status: str | None = Query(None),
        limit: int = Query(150, ge=1, le=500),
    ) -> dict[str, object]:
        agent.ensure_initialized()
        entries = agent.planner.list_entries(limit=limit)
        if phase:
            entries = [e for e in entries if e.phase == phase]
        if status:
            entries = [e for e in entries if e.status == status]
        return {"entries": [e.model_dump() for e in entries]}

    @app.post("/api/plan")
    def regenerate_plan(req: PlanRequest) -> dict[str, object]:
        s_date = date.fromisoformat(req.start_date) if req.start_date else None
        e_date = date.fromisoformat(req.exam_date)
        entries = agent.build_or_refresh_plan(
            start_date=s_date,
            exam_date=e_date,
            daily_minutes=req.daily_minutes,
        )
        return {"total_days": len(entries), "entries": [e.model_dump() for e in entries[:30]]}

    @app.post("/api/plan/{study_date}/status")
    def update_day_status(study_date: str, req: StatusUpdateRequest) -> dict[str, object]:
        updated = agent.mark_completed(study_date=study_date, status=req.status, notes=req.notes)
        if not updated:
            raise HTTPException(status_code=404, detail=f"No planned session found for {study_date}")
        return {"entry": updated.model_dump(), "progress": agent.planner.get_progress_summary()}

    @app.get("/api/today")
    def get_today(study_date: str | None = Query(None, alias="date")) -> dict[str, object]:
        target = date.fromisoformat(study_date) if study_date else None
        entry, bundle = agent.get_today_bundle(target_date=target)
        return {
            "entry": entry.model_dump(),
            "bundle": bundle.model_dump(),
            "progress": agent.planner.get_progress_summary(),
        }

    @app.post("/api/quiz/answer")
    def submit_quiz_answer(req: QuizAnswerRequest) -> dict[str, object]:
        is_correct = agent.planner.record_quiz_attempt(
            study_date=req.study_date,
            unit_id=req.unit_id,
            question=req.question,
            selected_index=req.selected_index,
            correct_index=req.correct_index,
        )
        return {"is_correct": is_correct, "progress": agent.planner.get_progress_summary()}

    @app.post("/api/chat")
    def chat_with_tutor(req: ChatRequest) -> dict[str, str]:
        snapshot, default_entry = agent.ensure_initialized()
        entry = (
            agent.planner.get_entry_for_date(date.fromisoformat(req.study_date))
            if req.study_date
            else default_entry
        ) or default_entry
        unit = agent.get_unit_for_entry(snapshot, entry)
        return agent.study_ai.answer_question(
            question=req.question,
            unit=unit,
            entry=entry,
            api_key_override=req.gemini_api_key,
        )

    @app.post("/api/alerts/trigger")
    def trigger_alert(req: AlertTriggerRequest) -> dict[str, object]:
        target = date.fromisoformat(req.study_date) if req.study_date else None
        return agent.trigger_alert(slot=req.slot, send_toast=req.send_toast, target_date=target)

    @app.get("/api/alerts/ics", response_class=PlainTextResponse)
    def download_ics_schedule() -> PlainTextResponse:
        """Generate a recurring .ics calendar file for 08:30, 13:30, and 20:30 daily alerts."""
        today = datetime.now(cfg.tz).date()
        tzid = cfg.timezone_name
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//GARP RAI Study Agent//EN",
            "CALSCALE:GREGORIAN",
            "X-WR-CALNAME:GARP RAI 3x Daily Study Alerts",
        ]
        for slot in cfg.alert_slots:
            dt_start = f"{today.strftime('%Y%m%d')}T{slot.hour:02d}{slot.minute:02d}00"
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:garp-rai-{slot.slot}@garp-rai-agent",
                    f"DTSTART;TZID={tzid}:{dt_start}",
                    "DURATION:PT15M",
                    f"RRULE:FREQ=DAILY;UNTIL=20270403T235959Z",
                    f"SUMMARY:GARP RAI — {slot.title}",
                    f"DESCRIPTION:{slot.purpose}",
                    "BEGIN:VALARM",
                    "TRIGGER:-PT0M",
                    "ACTION:DISPLAY",
                    f"DESCRIPTION:GARP RAI — {slot.title}",
                    "END:VALARM",
                    "END:VEVENT",
                ]
            )
        lines.append("END:VCALENDAR")
        return PlainTextResponse(
            "\r\n".join(lines) + "\r\n",
            headers={"Content-Disposition": 'attachment; filename="garp_rai_3x_daily_alerts.ics"'},
        )

    return app


app = create_app()


def main() -> None:
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
