# GARP RAI™ & 2027 FRM® Browser Study Agent

A shareable browser-based AI study agent for both the **GARP Risk and AI (RAI™) Certificate** (`https://www.garp.org/rai`) and **2027 GARP FRM® Part I & Part II** (`https://www.garp.org/frm`). Built for working professionals at **30 minutes/day**, with curated study material links, YouTube explainers, adaptive daily planning, AI study tutoring, MCQ quizzes, flashcards, and **thrice-daily study alerts** (`08:30`, `13:30`, `20:30`).

## Features

- **Multi-Program Switcher**: Switch in one click between **GARP RAI™ (Apr/Oct 2027)**, **2027 FRM® Part I (May/Aug/Nov 2027)**, and **2027 FRM® Part II (May/Aug/Nov 2027)** — pre-loaded with official modules, chapters, and Learning Objectives.

- **Browser Study Dashboard**: Interactive single-page web app (`http://127.0.0.1:8000`) with Today's Study Brief, Flip Flashcards, Active-Recall MCQ Quiz, AI Study Tutor Chat, Daily Planner, and Curriculum & PDF Upload.
- **Live Curriculum Extractor**: Scrapes `garp.org/rai` modules, all 11 *Tools and Techniques* chapters, exam structure (80 MCQs / 4 hours), and 2027 exam dates.
- **In-Browser PDF/Notes Upload**: Drag-and-drop official GARP Candidate Guide, Study Guide & Learning Objectives PDFs, or `.md`/`.txt` notes to ground daily briefs and tutor answers.
- **Adaptive Daily Planner**: Paced SQLite-backed schedule from today through the April 3–11, 2027 exam window with spaced-repetition review days, mock exam blocks, and a 3-day exam taper.
- **Thrice-Daily Alerts (`08:30`, `13:30`, `20:30`)**:
  - Browser Web Notifications while the app tab is open
  - One-click **`.ics` Calendar Export** for Google Calendar / Outlook / Apple Calendar phone & desktop alerts
  - Optional Windows desktop Toast notifications via CLI / Windows Task Scheduler
- **Optional LLM Upgrade**: Works offline out-of-the-box with a curated GARP RAI knowledge engine, and automatically upgrades to Gemini (`GEMINI_API_KEY`), OpenAI (`OPENAI_API_KEY`), or Anthropic (`ANTHROPIC_API_KEY`) when configured.

## Quick Start (Run in Browser)

```bash
git clone https://github.com/raviteja080/garp-rai-study-agent.git
cd garp-rai-study-agent
pip install -r requirements.txt
pip install -e . --no-deps
python -m garp_rai_agent.web
```

Then open **http://127.0.0.1:8000** in your browser.

### Optional: Run with Docker

```bash
docker build -t garp-rai-agent .
docker run -p 8000:8000 garp-rai-agent
```

## CLI Usage

```bash
python -m garp_rai_agent.cli serve --port 8000   # Launch browser app
python -m garp_rai_agent.cli sync                # Sync live garp.org/rai curriculum
python -m garp_rai_agent.cli ingest              # Index PDFs/notes in materials/
python -m garp_rai_agent.cli plan --daily-minutes 60 --exam-date 2027-04-03
python -m garp_rai_agent.cli today               # Terminal study brief
python -m garp_rai_agent.cli quiz                # Interactive terminal quiz
python -m garp_rai_agent.cli alert --slot morning
python -m garp_rai_agent.cli complete
python -m garp_rai_agent.cli status
```
