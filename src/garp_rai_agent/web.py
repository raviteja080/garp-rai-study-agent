"""FastAPI web server and browser-based GARP RAI & 2027 FRM AI Study Agent."""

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
from .config import AgentConfig, ProgramId

STATIC_DIR = Path(__file__).resolve().parent / "static"

_PROGRAM_META: dict[str, dict[str, object]] = {
    "rai": {
        "label": "GARP RAI™ (Risk & AI)",
        "default_exam_date": "2027-04-03",
        "windows": [
            {"label": "April 2027 (Apr 3–11)", "date": "2027-04-03"},
            {"label": "October 2027 (Oct 2–10)", "date": "2027-10-02"},
        ],
    },
    "frm-part1": {
        "label": "2027 FRM® Part I",
        "default_exam_date": "2027-05-08",
        "windows": [
            {"label": "May 2027 (May 8–13)", "date": "2027-05-08"},
            {"label": "August 2027 (Aug 13–14 AM)", "date": "2027-08-13"},
            {"label": "November 2027 (Nov 13–18)", "date": "2027-11-13"},
        ],
    },
    "frm-part2": {
        "label": "2027 FRM® Part II",
        "default_exam_date": "2027-05-15",
        "windows": [
            {"label": "May 2027 (May 15–17)", "date": "2027-05-15"},
            {"label": "August 2027 (Aug 13–14 PM)", "date": "2027-08-13"},
            {"label": "November 2027 (Nov 20–22)", "date": "2027-11-20"},
        ],
    },
}


class PlanRequest(BaseModel):
    program: ProgramId = "rai"
    daily_minutes: int = 30
    exam_date: str = "2027-04-03"
    start_date: str | None = None


class StatusUpdateRequest(BaseModel):
    program: ProgramId = "rai"
    status: Literal["pending", "in_progress", "completed", "skipped"] = "completed"
    notes: str | None = None


class QuizAnswerRequest(BaseModel):
    program: ProgramId = "rai"
    study_date: str
    unit_id: str
    question: str
    selected_index: int
    correct_index: int


class ChatRequest(BaseModel):
    program: ProgramId = "rai"
    question: str
    study_date: str | None = None
    gemini_api_key: str | None = None


class AlertTriggerRequest(BaseModel):
    program: ProgramId = "rai"
    slot: Literal["morning", "afternoon", "evening"]
    send_toast: bool = False
    study_date: str | None = None


def create_app(config: AgentConfig | None = None) -> FastAPI:
    """Create the FastAPI application serving the browser UI and JSON API."""
    base_cfg = config or AgentConfig()
    agents: dict[str, GarpRaiAgent] = {}

    def agent_for(program: ProgramId) -> GarpRaiAgent:
        if program not in agents:
            cfg = AgentConfig(
                project_root=base_cfg.project_root,
                program=program,
                timezone_name=base_cfg.timezone_name,
                daily_study_minutes=base_cfg.daily_study_minutes,
            )
            agents[program] = GarpRaiAgent(cfg)
        return agents[program]

    app = FastAPI(
        title="GARP RAI & 2027 FRM Study Agent",
        description="Browser-based AI study agent for GARP RAI and 2027 FRM Part I & II.",
        version="0.3.0",
    )

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/programs")
    def list_programs() -> dict[str, object]:
        return {"programs": _PROGRAM_META}

    @app.get("/api/status")
    def get_status(program: ProgramId = Query("rai")) -> dict[str, object]:
        ag = agent_for(program)
        snapshot, today_entry = ag.ensure_initialized()
        progress = ag.planner.get_progress_summary()
        index = ag.ingestor.load_index()
        return {
            "program": program,
            "program_meta": _PROGRAM_META[program],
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
                for s in ag.config.alert_slots
            ],
        }

    @app.post("/api/sync")
    def sync_curriculum(program: ProgramId = Query("rai")) -> dict[str, object]:
        ag = agent_for(program)
        snapshot = ag.sync_curriculum(force_refresh=True)
        return {
            "program": program,
            "extracted_at": snapshot.extracted_at,
            "modules": len(snapshot.modules),
            "units": len(snapshot.units),
            "snapshot": snapshot.model_dump(),
        }

    @app.get("/api/curriculum")
    def get_curriculum(program: ProgramId = Query("rai")) -> dict[str, object]:
        ag = agent_for(program)
        snapshot, _ = ag.ensure_initialized()
        return snapshot.model_dump()

    @app.get("/api/materials")
    def list_materials(program: ProgramId = Query("rai")) -> dict[str, object]:
        ag = agent_for(program)
        ag.config.ensure_dirs()
        index = ag.ingestor.load_index()
        files = [
            p.name
            for p in sorted(ag.config.materials_dir.iterdir())
            if p.is_file() and p.name.lower() != "readme.md"
        ]
        return {
            "files_on_disk": files,
            "indexed_files": index.files if index else {},
            "chunk_count": len(index.chunks) if index else 0,
            "updated_at": index.updated_at if index else None,
        }

    @app.post("/api/upload")
    async def upload_material(
        file: UploadFile = File(...),
        program: ProgramId = Query("rai"),
    ) -> dict[str, object]:
        ag = agent_for(program)
        ag.config.ensure_dirs()
        if not file.filename:
            raise HTTPException(status_code=400, detail="Missing filename.")
        safe_name = Path(file.filename).name
        ext = Path(safe_name).suffix.lower()
        if ext not in {".pdf", ".md", ".txt"}:
            raise HTTPException(status_code=400, detail="Supported formats: .pdf, .md, .txt")
        dest = ag.config.materials_dir / safe_name
        content = await file.read()
        dest.write_bytes(content)
        index = ag.ingest_materials()
        return {
            "uploaded": safe_name,
            "bytes": len(content),
            "total_files": len(index.files),
            "total_chunks": len(index.chunks),
        }

    @app.post("/api/ingest")
    def reindex_materials(program: ProgramId = Query("rai")) -> dict[str, object]:
        ag = agent_for(program)
        index = ag.ingest_materials()
        return {"total_files": len(index.files), "total_chunks": len(index.chunks)}

    @app.get("/api/plan")
    def get_plan(
        program: ProgramId = Query("rai"),
        phase: str | None = Query(None),
        status: str | None = Query(None),
        limit: int = Query(400, ge=1, le=500),
    ) -> dict[str, object]:
        ag = agent_for(program)
        ag.ensure_initialized()
        entries = ag.planner.list_entries(limit=limit)
        if phase:
            entries = [e for e in entries if e.phase == phase]
        if status:
            entries = [e for e in entries if e.status == status]
        return {"entries": [e.model_dump() for e in entries]}

    @app.post("/api/plan")
    def regenerate_plan(req: PlanRequest) -> dict[str, object]:
        ag = agent_for(req.program)
        s_date = date.fromisoformat(req.start_date) if req.start_date else None
        e_date = date.fromisoformat(req.exam_date)
        ag.config.target_exam_date = req.exam_date
        entries = ag.build_or_refresh_plan(
            start_date=s_date,
            exam_date=e_date,
            daily_minutes=req.daily_minutes,
        )
        return {"total_days": len(entries), "entries": [e.model_dump() for e in entries[:30]]}

    @app.post("/api/plan/{study_date}/status")
    def update_day_status(study_date: str, req: StatusUpdateRequest) -> dict[str, object]:
        ag = agent_for(req.program)
        updated = ag.mark_completed(study_date=study_date, status=req.status, notes=req.notes)
        if not updated:
            raise HTTPException(status_code=404, detail=f"No planned session found for {study_date}")
        return {"entry": updated.model_dump(), "progress": ag.planner.get_progress_summary()}

    @app.get("/api/today")
    def get_today(
        program: ProgramId = Query("rai"),
        study_date: str | None = Query(None, alias="date"),
    ) -> dict[str, object]:
        ag = agent_for(program)
        target = date.fromisoformat(study_date) if study_date else None
        entry, bundle = ag.get_today_bundle(target_date=target)
        return {
            "program": program,
            "program_meta": _PROGRAM_META[program],
            "entry": entry.model_dump(),
            "bundle": bundle.model_dump(),
            "progress": ag.planner.get_progress_summary(),
        }

    @app.post("/api/quiz/answer")
    def submit_quiz_answer(req: QuizAnswerRequest) -> dict[str, object]:
        ag = agent_for(req.program)
        is_correct = ag.planner.record_quiz_attempt(
            study_date=req.study_date,
            unit_id=req.unit_id,
            question=req.question,
            selected_index=req.selected_index,
            correct_index=req.correct_index,
        )
        return {"is_correct": is_correct, "progress": ag.planner.get_progress_summary()}

    @app.post("/api/chat")
    def chat_with_tutor(req: ChatRequest) -> dict[str, str]:
        ag = agent_for(req.program)
        snapshot, default_entry = ag.ensure_initialized()
        entry = (
            ag.planner.get_entry_for_date(date.fromisoformat(req.study_date))
            if req.study_date
            else default_entry
        ) or default_entry
        unit = ag.get_unit_for_entry(snapshot, entry)
        return ag.study_ai.answer_question(
            question=req.question,
            unit=unit,
            entry=entry,
            api_key_override=req.gemini_api_key,
        )

    @app.post("/api/alerts/trigger")
    def trigger_alert(req: AlertTriggerRequest) -> dict[str, object]:
        ag = agent_for(req.program)
        target = date.fromisoformat(req.study_date) if req.study_date else None
        return ag.trigger_alert(slot=req.slot, send_toast=req.send_toast, target_date=target)

    @app.get("/api/alerts/ics", response_class=PlainTextResponse)
    def download_ics_schedule(program: ProgramId = Query("rai")) -> PlainTextResponse:
        """Generate a recurring .ics calendar file for 08:30, 13:30, and 20:30 daily alerts."""
        ag = agent_for(program)
        today = datetime.now(ag.config.tz).date()
        tzid = ag.config.timezone_name
        label = str(_PROGRAM_META[program]["label"])
        until = str(_PROGRAM_META[program]["default_exam_date"]).replace("-", "")
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//GARP Study Agent//EN",
            "CALSCALE:GREGORIAN",
            f"X-WR-CALNAME:{label} 3x Daily Study Alerts",
        ]
        for slot in ag.config.alert_slots:
            dt_start = f"{today.strftime('%Y%m%d')}T{slot.hour:02d}{slot.minute:02d}00"
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:garp-{program}-{slot.slot}@garp-study-agent",
                    f"DTSTART;TZID={tzid}:{dt_start}",
                    "DURATION:PT15M",
                    f"RRULE:FREQ=DAILY;UNTIL={until}T235959Z",
                    f"SUMMARY:{label} — {slot.title}",
                    f"DESCRIPTION:{slot.purpose}",
                    "BEGIN:VALARM",
                    "TRIGGER:-PT0M",
                    "ACTION:DISPLAY",
                    f"DESCRIPTION:{label} — {slot.title}",
                    "END:VALARM",
                    "END:VEVENT",
                ]
            )
        lines.append("END:VCALENDAR")
        return PlainTextResponse(
            "\r\n".join(lines) + "\r\n",
            headers={"Content-Disposition": f'attachment; filename="garp_{program}_3x_daily_alerts.ics"'},
        )

    return app


app = create_app()


def main() -> None:
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
