# GARP RAI™ & 2027 FRM® Browser Study Agent

A shareable browser-based AI study agent for both the **GARP Risk and AI (RAI™) Certificate** (`https://www.garp.org/rai`) and **2027 GARP FRM® Part I & Part II** (`https://www.garp.org/frm`). Built for working professionals at **30 minutes/day**, with pre-loaded curriculum & learning objectives, curated study material links, YouTube explainers, adaptive daily planning, AI study tutoring, MCQ quizzes, flip flashcards, and **thrice-daily study alerts** (`08:30`, `13:30`, `20:30`).

---

## How to Launch in Your Browser (Step-by-Step)

### Prerequisites
- **Python 3.11+** ([python.org/downloads](https://www.python.org/downloads/)) — on Windows, check **"Add python.exe to PATH"** during install.
- **Git** ([git-scm.com](https://git-scm.com/downloads)).

### Option 1: Windows (PowerShell)

1. Open **PowerShell** and run:
   ```powershell
   git clone https://github.com/raviteja080/garp-rai-study-agent.git
   cd garp-rai-study-agent
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   pip install -e . --no-deps
   python -m garp_rai_agent.web
   ```
2. Open your browser and go to: **http://127.0.0.1:8000**

> **Next time you want to launch it:**
> ```powershell
> cd garp-rai-study-agent
> .\.venv\Scripts\Activate.ps1
> python -m garp_rai_agent.web
> ```
> *(If PowerShell blocks `Activate.ps1`, run `.\.venv\Scripts\python.exe -m garp_rai_agent.web` directly instead.)*

### Option 2: Mac / Linux (Terminal)

1. Open **Terminal** and run:
   ```bash
   git clone https://github.com/raviteja080/garp-rai-study-agent.git
   cd garp-rai-study-agent
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   pip install -e . --no-deps
   python -m garp_rai_agent.web
   ```
2. Open your browser and go to: **http://127.0.0.1:8000**

### Option 3: Docker (One-Command Launch)

```bash
git clone https://github.com/raviteja080/garp-rai-study-agent.git
cd garp-rai-study-agent
docker build -t garp-rai-agent .
docker run -p 8000:8000 garp-rai-agent
```
Then open **http://127.0.0.1:8000** in your browser.

---

## First-Time Setup Inside the Browser (2 Minutes)

1. **Pick Your Exam Track (Top-Right Dropdown):**
   - **GARP RAI™ (Risk & AI)** — April 2027 or October 2027
   - **2027 FRM® Part I** — May, August, or November 2027 *(pre-loaded)*
   - **2027 FRM® Part II** — May, August, or November 2027 *(pre-loaded)*
2. **Verify Your 30 Min/Day Schedule:**
   - Open **Daily Planner** → pick your **Exam Window** → keep **Daily Minutes = 30** → click **Rebuild Schedule** if you change the date.
3. **Turn On Thrice-Daily Alerts (`08:30`, `13:30`, `20:30`):**
   - Open **3x/Day Alerts** → click **Enable Browser Notifications** (pings you whenever the tab is open).
   - Click **Download 3x/Day .ICS Calendar** and import it into **Google Calendar / Outlook / Apple Calendar** so you get reminders on your phone even when your laptop is off.
4. *(Optional)* **Upload PDFs or Add a Gemini API Key:**
   - Open **Curriculum & PDFs** to upload any personal notes or official GARP PDFs.
   - Open **AI Study Tutor** and paste a Gemini API key if you want open-ended conversational LLM tutoring (works offline out-of-the-box without a key).

---

## Recommended 30-Minute/Day Working-Professional Routine

- **08:30 AM (10 min — Morning Coffee):** Read **Today's Study** brief, Learning Objectives, and Risk Lens.
- **01:30 PM (5 min — Lunch Break):** Complete the **Practice Quiz** (2–3 exam-style MCQs).
- **08:30 PM (15 min — Evening Wrap-Up):** Watch one of the linked **YouTube Video Explainers**, flip the **3 Flashcards**, and click **Mark Day Complete**.

---

## Features

- **Multi-Program Switcher**: Switch in one click between **GARP RAI™**, **2027 FRM® Part I**, and **2027 FRM® Part II**, each with isolated progress and quiz history in SQLite.
- **Live Curriculum Extractor**: Scrapes `garp.org/rai` modules, all 11 *Tools and Techniques* chapters, and 2027 exam dates; 2027 FRM Part I & II chapters and Learning Objectives are pre-bundled.
- **Curated Resource & YouTube Links**: Every day's screen includes verified GARP pages, NIST/EU AI Act/OECD frameworks, and YouTube channels (StatQuest, 3Blue1Brown, Andrej Karpathy, Bionic Turtle, AnalystPrep, GARP).
- **In-Browser PDF/Notes Upload**: Upload `.pdf`, `.md`, or `.txt` files to ground daily briefs and tutor responses.
- **Adaptive Daily Planner**: Paced schedule with Foundations, Applied Deep Dives, Weekly Spaced-Repetition Reviews, Timed Mock Exam Blocks, and a 3-day Exam Taper.

---

## CLI Usage (Optional)

```bash
python -m garp_rai_agent.cli serve --port 8000                  # Launch browser app
python -m garp_rai_agent.cli sync --program rai                 # Sync live garp.org/rai curriculum
python -m garp_rai_agent.cli plan --program frm-part1 -m 30     # Build 30-min/day FRM Part I plan
python -m garp_rai_agent.cli today --program rai                # Terminal study brief
python -m garp_rai_agent.cli quiz --program rai                 # Interactive terminal quiz
python -m garp_rai_agent.cli alert --slot morning               # Windows Toast alert + markdown digest
python -m garp_rai_agent.cli complete                           # Mark today's study session complete
python -m garp_rai_agent.cli status                             # View progress & quiz accuracy
```
