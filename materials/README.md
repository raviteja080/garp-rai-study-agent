# GARP RAI Study Materials Drop-In Folder

Place any official GARP RAI PDFs, study guides, or personal notes in this folder:
- `2027-RAI-Candidate-Guide.pdf`
- `2027-RAI-Study-Guide-and-Learning-Objectives.pdf`
- Official GARP Learning chapter exports or personal `.md` / `.txt` notes

Then run:
```powershell
python -m garp_rai_agent.cli ingest
```
The agent will extract text, align sections to the 5 GARP RAI curriculum modules, and weave your materials directly into daily study briefs, flashcards, and recall quizzes.
