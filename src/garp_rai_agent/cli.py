"""Typer CLI for the GARP Risk and AI (RAI) Study Agent."""

from __future__ import annotations

import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Literal, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .agent import GarpRaiAgent
from .config import AgentConfig, ProgramId

app = typer.Typer(
    name="rai-agent",
    help="GARP Risk and AI (RAI) Certificate Study Agent: extractor, daily planner, AI notes, and 3x/day alerts.",
    no_args_is_help=True,
)
console = Console()


def _agent(program: ProgramId = "rai") -> GarpRaiAgent:
    return GarpRaiAgent(AgentConfig(program=program))


@app.command()
def sync(
    program: ProgramId = typer.Option("rai", "--program", help="Program: rai, frm-part1, or frm-part2."),
) -> None:
    """Extract live curriculum, modules, chapters, and exam dates."""
    agent = _agent(program)
    with console.status("Extracting curriculum and 2027 exam logistics from garp.org/rai..."):
        snapshot = agent.sync_curriculum(force_refresh=True)

    table = Table(title=f"Extracted {snapshot.program_name} ({len(snapshot.units)} Study Units)")
    table.add_column("#", justify="right", style="cyan")
    table.add_column("Module", style="bold")
    table.add_column("Chapters / Units", justify="right")
    table.add_column("Optional")
    for mod in snapshot.modules:
        unit_count = sum(1 for u in snapshot.units if u.module_id == mod.module_id)
        table.add_row(str(mod.order_index), mod.title, str(unit_count), "Yes" if mod.is_optional else "No")
    console.print(table)
    console.print(f"[green]Saved curriculum snapshot to[/green] {agent.config.curriculum_path}")


@app.command()
def ingest(
    file: Optional[Path] = typer.Option(None, "--file", "-f", help="Optional extra PDF/MD/TXT file to include."),
    program: ProgramId = typer.Option("rai", "--program", help="Program: rai, frm-part1, or frm-part2."),
) -> None:
    """Ingest local PDF, Markdown, or text study materials from materials/."""
    agent = _agent(program)
    extra = [file] if file else None
    with console.status("Indexing local study materials..."):
        index = agent.ingest_materials(extra_paths=extra)
    console.print(
        f"[green]Indexed {len(index.chunks)} chunks from {len(index.files)} file(s)[/green] "
        f"into {agent.config.materials_index_path}"
    )


@app.command()
def plan(
    daily_minutes: int = typer.Option(30, "--daily-minutes", "-m", help="Target study minutes per day."),
    exam_date: Optional[str] = typer.Option(None, "--exam-date", help="Target exam date (YYYY-MM-DD)."),
    start_date: Optional[str] = typer.Option(None, "--start-date", help="Plan start date (YYYY-MM-DD)."),
    days: int = typer.Option(14, "--show", "-n", help="Number of upcoming plan days to display."),
    program: ProgramId = typer.Option("rai", "--program", help="Program: rai, frm-part1, or frm-part2."),
) -> None:
    """Generate or refresh the adaptive daily study planner."""
    agent = _agent(program)
    s_date = date.fromisoformat(start_date) if start_date else None
    resolved_exam = exam_date or agent.config.target_exam_date
    e_date = date.fromisoformat(resolved_exam)
    entries = agent.build_or_refresh_plan(
        start_date=s_date,
        exam_date=e_date,
        daily_minutes=daily_minutes,
    )
    table = Table(title=f"{program.upper()} Daily Planner ({len(entries)} total days -> {resolved_exam})")
    table.add_column("Day", justify="right", style="cyan")
    table.add_column("Date", style="green")
    table.add_column("Phase")
    table.add_column("Type")
    table.add_column("Topic", style="bold")
    table.add_column("Min", justify="right")
    table.add_column("Status")

    for e in entries[:days]:
        table.add_row(
            str(e.day_number),
            e.study_date,
            e.phase,
            e.session_type,
            e.topic_title,
            str(e.planned_minutes),
            e.status,
        )
    console.print(table)


@app.command()
def today(
    study_date: Optional[str] = typer.Option(None, "--date", "-d", help="View plan for YYYY-MM-DD."),
    program: ProgramId = typer.Option("rai", "--program", help="Program: rai, frm-part1, or frm-part2."),
) -> None:
    """Display today's study brief, learning objectives, excerpts, and flashcards."""
    agent = _agent(program)
    target = date.fromisoformat(study_date) if study_date else None
    entry, bundle = agent.get_today_bundle(target_date=target)

    console.print(
        Panel.fit(
            f"[bold cyan]Day {entry.day_number} ({entry.study_date})[/bold cyan] | "
            f"[yellow]{entry.phase}[/yellow] | {entry.planned_minutes} min\n"
            f"[bold]{bundle.topic_title}[/bold] ({bundle.module_title})\n\n"
            f"{bundle.executive_summary}",
            title=f"GARP RAI Study Brief [{bundle.generated_by}]",
        )
    )
    console.print("\n[bold]Learning Objectives:[/bold]")
    for lo in bundle.learning_objectives:
        console.print(f"  - {lo}")
    console.print("\n[bold]Key Concepts:[/bold] " + ", ".join(bundle.key_concepts))
    console.print(f"\n[bold]Risk & Governance Lens:[/bold] {bundle.risk_implications}")
    if bundle.material_excerpts:
        console.print("\n[bold]Local Material Excerpts:[/bold]")
        for ex in bundle.material_excerpts:
            console.print(f"  > {ex}")
    console.print("\n[bold]Flashcards:[/bold]")
    for idx, fc in enumerate(bundle.flashcards, start=1):
        console.print(f"  {idx}. [cyan]{fc.front}[/cyan]\n     -> {fc.back}")


@app.command()
def quiz(
    program: ProgramId = typer.Option("rai", "--program", help="Program: rai, frm-part1, or frm-part2."),
) -> None:
    """Run an interactive active-recall quiz for today's study topic."""
    agent = _agent(program)
    entry, bundle = agent.get_today_bundle()
    labels = ["A", "B", "C", "D"]
    score = 0
    console.print(f"[bold]Active-Recall Quiz — Day {entry.day_number}: {bundle.topic_title}[/bold]\n")

    for i, q in enumerate(bundle.quiz_questions, start=1):
        console.print(f"[cyan]Q{i}. {q.question}[/cyan]")
        for j, opt in enumerate(q.options[:4]):
            console.print(f"  {labels[j]}. {opt}")
        ans = typer.prompt("Your answer (A/B/C/D)").strip().upper()
        selected_idx = labels.index(ans) if ans in labels else 0
        ok = agent.planner.record_quiz_attempt(
            study_date=entry.study_date,
            unit_id=q.unit_id,
            question=q.question,
            selected_index=selected_idx,
            correct_index=q.correct_index,
        )
        if ok:
            score += 1
            console.print(f"[green]Correct![/green] {q.explanation}\n")
        else:
            console.print(
                f"[red]Incorrect.[/red] Correct: [bold]{labels[q.correct_index]}[/bold] — {q.explanation}\n"
            )
    console.print(f"[bold]Score: {score}/{len(bundle.quiz_questions)}[/bold]")


@app.command()
def alert(
    slot: Literal["morning", "afternoon", "evening"] = typer.Option(
        ..., "--slot", "-s", help="Alert slot: morning (08:30), afternoon (13:30), or evening (20:30)."
    ),
    no_toast: bool = typer.Option(False, "--no-toast", help="Write digest only without Windows Toast popup."),
    program: ProgramId = typer.Option("rai", "--program", help="Program: rai, frm-part1, or frm-part2."),
) -> None:
    """Generate the scheduled digest and fire a Windows desktop Toast notification."""
    agent = _agent(program)
    result = agent.trigger_alert(slot=slot, send_toast=not no_toast)
    console.print(
        f"[green]Alert dispatched[/green] ({result['slot']}): {result['toast_title']}\n"
        f"Digest saved: {result['digest_path']} | Toast sent: {result['toast_sent']}"
    )


@app.command()
def complete(
    study_date: Optional[str] = typer.Option(None, "--date", "-d", help="Date to mark complete (YYYY-MM-DD)."),
    notes: Optional[str] = typer.Option(None, "--notes", "-n", help="Optional reflection or weak-area note."),
    program: ProgramId = typer.Option("rai", "--program", help="Program: rai, frm-part1, or frm-part2."),
) -> None:
    """Mark today's (or a specific date's) study session as completed."""
    agent = _agent(program)
    updated = agent.mark_completed(study_date=study_date, status="completed", notes=notes)
    if not updated:
        console.print("[red]No matching planned day found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]Completed Day {updated.day_number} ({updated.study_date}):[/green] {updated.topic_title}")


@app.command()
def status(
    program: ProgramId = typer.Option("rai", "--program", help="Program: rai, frm-part1, or frm-part2."),
) -> None:
    """Show overall study progress, quiz accuracy, and today's alerts."""
    agent = _agent(program)
    agent.ensure_initialized()
    summary = agent.planner.get_progress_summary()
    table = Table(title="GARP RAI Study Progress")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="bold")
    for k, v in summary.items():
        table.add_row(str(k), str(v))
    console.print(table)


@app.command("windows-tasks")
def windows_tasks(
    register: bool = typer.Option(False, "--register", help="Register the 3 daily tasks in Windows Task Scheduler."),
) -> None:
    """Show or register Windows Task Scheduler commands for 08:30, 13:30, and 20:30 alerts."""
    cfg = AgentConfig()
    py_exe = sys.executable
    src_dir = cfg.project_root / "src"
    commands = []
    for slot in cfg.alert_slots:
        task_name = f"GARP_RAI_Alert_{slot.slot.capitalize()}"
        time_str = f"{slot.hour:02d}:{slot.minute:02d}"
        action = (
            f'cmd /c "set PYTHONPATH={src_dir}&& "{py_exe}" -m garp_rai_agent.cli alert --slot {slot.slot}"'
        )
        cmd = [
            "schtasks",
            "/Create",
            "/F",
            "/SC",
            "DAILY",
            "/TN",
            task_name,
            "/TR",
            action,
            "/ST",
            time_str,
        ]
        commands.append((task_name, time_str, cmd))

    for name, tm, cmd in commands:
        console.print(f"[cyan]{name}[/cyan] @ {tm} IST:\n  {' '.join(cmd)}")
        if register:
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0:
                console.print(f"  [green]Registered {name}[/green]")
            else:
                console.print(f"  [red]Failed {name}:[/red] {res.stderr.strip()}")


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host", help="Bind host (use 0.0.0.0 for LAN/Docker sharing)."),
    port: int = typer.Option(8000, "--port", "-p", help="HTTP port for the browser UI."),
) -> None:
    """Launch the browser-based GARP RAI AI Study Agent web app."""
    import uvicorn
    from .web import create_app

    console.print(f"[green]Starting GARP RAI Browser Agent at[/green] http://{host}:{port}")
    uvicorn.run(create_app(), host=host, port=port)


if __name__ == "__main__":
    app()
