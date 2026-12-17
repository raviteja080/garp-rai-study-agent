"""Windows Toast notifications and markdown digest writer for thrice-daily study alerts."""

from __future__ import annotations

import html
import subprocess
import sys
from pathlib import Path

from .config import AgentConfig, AlertSlotConfig
from .models import DailyPlanEntry, StudyBundle

# Registered Windows PowerShell AppUserModelID so Windows 10/11 displays toasts reliably.
_POWERSHELL_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"


class AlertNotifier:
    """Renders study digests and dispatches native Windows Toast alerts."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self.config.ensure_dirs()

    def build_digest_markdown(
        self,
        slot_cfg: AlertSlotConfig,
        entry: DailyPlanEntry,
        bundle: StudyBundle,
        progress: dict[str, object],
    ) -> tuple[str, str, str]:
        """Return (toast_title, toast_body, full_markdown_digest)."""
        days_left = progress.get("days_until_exam", "?")
        if slot_cfg.slot == "morning":
            toast_title = f"GARP RAI Morning Brief (Day {entry.day_number})"
            toast_body = f"{entry.topic_title} ({entry.planned_minutes}m) | {days_left}d to exam"
            md = self._format_morning_md(slot_cfg, entry, bundle, progress)
        elif slot_cfg.slot == "afternoon":
            toast_title = f"GARP RAI Afternoon Quiz ({len(bundle.quiz_questions)} MCQs)"
            toast_body = f"Active recall: {entry.topic_title} | Run 'rai-agent quiz' to test yourself"
            md = self._format_afternoon_md(slot_cfg, entry, bundle, progress)
        else:
            toast_title = f"GARP RAI Evening Recap ({len(bundle.flashcards)} Flashcards)"
            toast_body = f"Wrap up Day {entry.day_number}: {entry.topic_title} | {progress.get('completion_pct', 0)}% done"
            md = self._format_evening_md(slot_cfg, entry, bundle, progress)

        return toast_title, toast_body, md

    def dispatch_alert(
        self,
        slot_name: str,
        entry: DailyPlanEntry,
        bundle: StudyBundle,
        progress: dict[str, object],
        send_toast: bool = True,
    ) -> tuple[Path, bool, str, str]:
        """Write digest markdown and optionally trigger a Windows Toast notification."""
        slot_cfg = self.config.get_slot(slot_name)
        toast_title, toast_body, md = self.build_digest_markdown(slot_cfg, entry, bundle, progress)

        digest_path = self.config.digests_dir / f"{entry.study_date}_{slot_cfg.slot}.md"
        digest_path.write_text(md, encoding="utf-8")

        toast_ok = False
        if send_toast:
            toast_ok = self.send_windows_toast(toast_title, toast_body)

        return digest_path, toast_ok, toast_title, toast_body

    @staticmethod
    def send_windows_toast(title: str, body: str) -> bool:
        """Display a native Windows 10/11 desktop Toast notification via WinRT."""
        if sys.platform != "win32":
            return False

        safe_title = html.escape(title[:120])
        safe_body = html.escape(body[:240])
        ps_script = f"""
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml('<toast duration="long"><visual><binding template="ToastText02"><text id="1">{safe_title}</text><text id="2">{safe_body}</text></binding></visual></toast>')
$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{_POWERSHELL_APP_ID}').Show($toast)
"""
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "-"],
                input=ps_script,
                text=True,
                capture_output=True,
                timeout=10,
            )
            return res.returncode == 0
        except Exception:
            return False

    @staticmethod
    def _format_morning_md(
        slot_cfg: AlertSlotConfig,
        entry: DailyPlanEntry,
        bundle: StudyBundle,
        progress: dict[str, object],
    ) -> str:
        los = "\n".join(f"- {lo}" for lo in bundle.learning_objectives)
        concepts = "\n".join(f"- **{c}**" for c in bundle.key_concepts)
        excerpts = (
            "\n".join(f"> {ex}" for ex in bundle.material_excerpts)
            if bundle.material_excerpts
            else "_No local PDFs matched yet — drop official GARP PDFs into `materials/` and run `ingest`._"
        )
        study_links_md = "\n".join(f"- [{l.title}]({l.url})" for l in bundle.study_links)
        yt_links_md = "\n".join(f"- [{l.title}]({l.url})" for l in bundle.youtube_links)
        return f"""# {slot_cfg.title} — {entry.study_date} (08:30 IST)

- **Day:** {entry.day_number} of {progress.get('total_planned_days')} ({progress.get('days_until_exam')} days until April 2027 exam)
- **Phase:** {entry.phase} (`{entry.session_type}`)
- **Module:** {bundle.module_title}
- **Today's Topic:** {bundle.topic_title}
- **Planned Study Time:** {entry.planned_minutes} minutes
- **Focus:** {entry.focus_prompt}

## Executive Study Brief
{bundle.executive_summary}

## Learning Objectives
{los}

## Key Concepts
{concepts}

## Risk & Governance Lens
{bundle.risk_implications}

## Study Material Links
{study_links_md}

## YouTube Video Explainers
{yt_links_md}

## Excerpts from Your Study Materials
{excerpts}

## Morning Action Checklist
- [ ] Read the executive brief and learning objectives ({max(10, entry.planned_minutes // 2)} min)
- [ ] Watch 1 concise YouTube explainer or review GARP Learning for **{bundle.topic_title}**
- [ ] Watch for the **13:30 IST** active-recall quiz alert
"""

    @staticmethod
    def _format_afternoon_md(
        slot_cfg: AlertSlotConfig,
        entry: DailyPlanEntry,
        bundle: StudyBundle,
        progress: dict[str, object],
    ) -> str:
        q_blocks = []
        ans_blocks = []
        labels = ["A", "B", "C", "D"]
        for i, q in enumerate(bundle.quiz_questions, start=1):
            opts = "\n".join(f"   {labels[j]}. {opt}" for j, opt in enumerate(q.options[:4]))
            q_blocks.append(f"### Question {i}\n{q.question}\n{opts}")
            ans_blocks.append(
                f"- **Q{i} Answer:** **{labels[q.correct_index]}** — {q.explanation}"
            )

        questions_md = "\n\n".join(q_blocks)
        answers_md = "\n".join(ans_blocks)
        return f"""# {slot_cfg.title} — {entry.study_date} (13:30 IST)

- **Day {entry.day_number} Topic:** {bundle.topic_title} ({bundle.module_title})
- **Days Until Exam:** {progress.get('days_until_exam')}

{questions_md}

---
<details>
<summary>Answer Key & Explanations (try answering first!)</summary>

{answers_md}

</details>

Run `python -m garp_rai_agent.cli quiz` in your terminal to answer interactively and log your score.
"""

    @staticmethod
    def _format_evening_md(
        slot_cfg: AlertSlotConfig,
        entry: DailyPlanEntry,
        bundle: StudyBundle,
        progress: dict[str, object],
    ) -> str:
        cards = "\n\n".join(
            f"**Card {i}:** {fc.front}\n- *Recall:* {fc.back}"
            for i, fc in enumerate(bundle.flashcards, start=1)
        )
        acc = progress.get("quiz_accuracy_pct")
        acc_str = f"{acc}%" if acc is not None else "No quizzes logged yet"
        return f"""# {slot_cfg.title} — {entry.study_date} (20:30 IST)

- **Day {entry.day_number} Topic:** {bundle.topic_title}
- **Overall Completion:** {progress.get('completed_days')}/{progress.get('total_planned_days')} days ({progress.get('completion_pct')}%)
- **Quiz Accuracy:** {acc_str}
- **Days Until April 2027 Exam:** {progress.get('days_until_exam')}

## Spaced-Repetition Flashcards
{cards}

## Evening Check-In
- [ ] Review all {len(bundle.flashcards)} flashcards above (5–10 min)
- [ ] Mark today complete: `python -m garp_rai_agent.cli complete`
"""
