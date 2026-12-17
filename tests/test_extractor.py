"""Unit tests for curriculum extraction and local material ingestion."""

from __future__ import annotations

from pathlib import Path

from garp_rai_agent.config import AgentConfig
from garp_rai_agent.extractor import GarpRaiExtractor, LocalMaterialsIngestor


SAMPLE_PROGRAM_EXAM_HTML = """
<html><body>
<div class="m_garp_accordion">
  <div>
    <ul>
      <li>
        <button class="no-button">AI and Risk: Intro and Overview</button>
        <div><p>Historical perspective on AI and ML risk fundamentals.</p></div>
      </li>
      <li>
        <button class="no-button">Tools and Techniques</button>
        <div>
          <p>In-depth look at AI/ML tools across chapters:</p>
          <ul>
            <li><p>Introduction to tools and techniques</p></li>
            <li><p>Unsupervised learning</p></li>
            <li><p>GenAI and LLMs</p></li>
          </ul>
        </div>
      </li>
      <li>
        <button class="no-button">Case Studies and Practitioner Perspectives (Optional)</button>
        <div><p>Optional applied case studies.</p></div>
      </li>
    </ul>
  </div>
</div>
</body></html>
"""

SAMPLE_LOGISTICS_HTML = """
<html><body>
<table>
  <tr><th>Exam Dates</th><td>Apr. 3-11, 2027</td></tr>
  <tr><th>Early Registration</th><td>Dec. 1, 2026 - Jan. 31, 2027</td></tr>
</table>
</body></html>
"""


def test_parse_curriculum_and_build_units(tmp_path: Path) -> None:
    from bs4 import BeautifulSoup

    cfg = AgentConfig(project_root=tmp_path)
    extractor = GarpRaiExtractor(cfg)
    modules = extractor._parse_curriculum_modules(BeautifulSoup(SAMPLE_PROGRAM_EXAM_HTML, "lxml"))
    assert len(modules) == 3
    assert modules[1].chapters == [
        "Introduction to tools and techniques",
        "Unsupervised learning",
        "GenAI and LLMs",
    ]
    assert modules[2].is_optional is True

    logistics = extractor._parse_exam_logistics(
        overview_soup=BeautifulSoup("<html>80 equally weighted four hours</html>", "lxml"),
        study_soup=BeautifulSoup("<html><a href='/landing/rai-candidate-guide'>2027 RAI Candidate Guide</a></html>", "lxml"),
        logistics_soup=BeautifulSoup(SAMPLE_LOGISTICS_HTML, "lxml"),
        faq_soup=BeautifulSoup("<html></html>", "lxml"),
    )
    assert logistics.question_count == 80
    assert any("Apr. 3-11, 2027" in w["summary"] for w in logistics.windows)

    units = extractor._build_study_units(modules)
    assert len(units) >= 6
    assert any(u.title == "GenAI and LLMs" for u in units)


def test_local_markdown_ingestion_matches_unit(tmp_path: Path) -> None:
    from bs4 import BeautifulSoup

    cfg = AgentConfig(project_root=tmp_path)
    cfg.ensure_dirs()
    extractor = GarpRaiExtractor(cfg)
    modules = extractor._parse_curriculum_modules(BeautifulSoup(SAMPLE_PROGRAM_EXAM_HTML, "lxml"))
    units = extractor._build_study_units(modules)
    from garp_rai_agent.models import CurriculumSnapshot, ExamLogistics

    snapshot = CurriculumSnapshot(
        source_urls=["https://www.garp.org/rai"],
        extracted_at="2026-12-17T08:30:00+05:30",
        modules=modules,
        units=units,
        exam_logistics=ExamLogistics(),
    )

    notes_path = cfg.materials_dir / "genai_notes.md"
    notes_path.write_text(
        "Learning Objective: Evaluate RAG vs. fine-tuning for hallucination mitigation in GenAI and LLMs.\n"
        "Transformer decoders use temperature sampling and retrieval grounding.",
        encoding="utf-8",
    )

    ingestor = LocalMaterialsIngestor(cfg)
    idx = ingestor.ingest(snapshot)
    assert "genai_notes.md" in idx.files
    assert len(idx.chunks) == 1
    assert idx.chunks[0].learning_objectives_found

    genai_unit = next(u for u in units if u.title == "GenAI and LLMs")
    matched = ingestor.retrieve_for_unit(genai_unit)
    assert len(matched) == 1
    assert matched[0].source_file == "genai_notes.md"
