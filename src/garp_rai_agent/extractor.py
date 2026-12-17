"""Curriculum scraper for garp.org/rai and local PDF/Markdown study material ingestor."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Iterable

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

from .config import AgentConfig
from .frm_catalog import build_frm_snapshot
from .models import (
    CurriculumModule,
    CurriculumSnapshot,
    ExamLogistics,
    MaterialChunk,
    MaterialsIndex,
    StudyUnit,
)

RAI_URLS = [
    "https://www.garp.org/rai",
    "https://www.garp.org/rai/program-exam",
    "https://www.garp.org/rai/study-materials",
    "https://www.garp.org/rai/exam-logistics",
    "https://www.garp.org/rai/frequently-asked-questions",
]

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) GARP-RAI-StudyAgent/0.1"

# Granular sub-topic decomposition for modules that do not list individual chapters on the public webpage.
_MODULE_SUBTOPICS: dict[str, list[tuple[str, str, list[str], float]]] = {
    "ai-and-risk-intro-and-overview": [
        (
            "History and Evolution of Artificial Intelligence",
            "Origins of symbolic AI, AI winters, statistical learning shift, deep learning breakthroughs, and foundation models.",
            ["Symbolic AI vs. ML", "Turing Test", "AI Winters", "Deep Learning inflection"],
            2.0,
        ),
        (
            "Core Machine Learning & Generative AI Paradigms",
            "Supervised, unsupervised, semi-supervised, reinforcement learning, and Generative AI / LLM paradigms in financial and enterprise contexts.",
            ["ML Paradigms", "Discriminative vs. Generative AI", "Foundation Models", "Financial AI use cases"],
            2.5,
        ),
        (
            "Introduction to AI/ML Risk Landscape",
            "Novel operational, model, data, ethical, and third-party risks introduced when organizations adopt AI/ML.",
            ["Model opacity", "Data drift", "Automation bias", "AI risk taxonomy"],
            2.0,
        ),
    ],
    "risks-and-risk-factors": [
        (
            "Algorithmic Fairness and Sources of Bias",
            "Definitions of algorithmic fairness, disparate impact vs. treatment, historical/representation/measurement/aggregation biases, and mitigation trade-offs.",
            ["Demographic parity", "Equalized odds", "Historical & selection bias", "Fairness-accuracy trade-off"],
            3.0,
        ),
        (
            "Explainability and Interpretability",
            "Global vs. local interpretability, intrinsic interpretable models vs. post-hoc explainers (SHAP, LIME), and stakeholder communication.",
            ["Global vs. local explanations", "SHAP & LIME", "Surrogate models", "Black-box risk"],
            3.0,
        ),
        (
            "Human Autonomy, Manipulation, and Reputational Risk",
            "Loss of human agency, automation complacency, AI-driven behavioral manipulation, misinformation, and institutional reputational damage.",
            ["Human-in-the-loop", "Automation bias", "Dark patterns & manipulation", "Brand & trust risk"],
            2.5,
        ),
        (
            "Systemic, Existential, and Global AI Risks",
            "Correlated model failures in financial markets, concentration risk in foundation model providers, security/adversarial attacks, and long-term global risks.",
            ["Herding & systemic risk", "Adversarial ML & prompt injection", "Vendor concentration", "Global AI risk"],
            2.5,
        ),
    ],
    "responsible-and-ethical-ai": [
        (
            "Ethical Frameworks and Responsible AI Principles",
            "Core pillars of trustworthy AI: transparency, accountability, fairness, safety/robustness, privacy, and human oversight.",
            ["OECD AI Principles", "Accountability & auditability", "Privacy by design", "Trustworthy AI lifecycle"],
            2.5,
        ),
        (
            "Organizational AI Ethics & Governance Challenges",
            "Operationalizing ethical principles across product, risk, legal, and engineering teams; resolving conflicting incentives and third-party AI risk.",
            ["AI Ethics Boards", "Three Lines of Defense", "Vendor & third-party AI risk", "Policy-to-practice gaps"],
            2.5,
        ),
        (
            "Global AI Governance Initiatives and Regulations",
            "Comparative overview of EU AI Act risk tiers, NIST AI RMF, financial regulatory expectations (SR 11-7 / model risk), and global standards.",
            ["EU AI Act", "NIST AI RMF", "ISO/IEC 42001", "Financial supervisory alignment"],
            3.0,
        ),
    ],
    "data-and-ai-model-governance": [
        (
            "AI/ML Model Risk Management & Validation Lifecycle",
            "End-to-end governance from problem formulation, development, independent validation, deployment, ongoing monitoring, to decommissioning.",
            ["Model inventory & tiering", "Independent validation", "Champion-challenger testing", "Decommissioning"],
            3.0,
        ),
        (
            "Data Governance, Lineage, and Model Opacity Controls",
            "Managing training/testing data quality, lineage, consent/copyright, PII protection, drift detection, and controls for opaque ML models.",
            ["Data lineage & quality", "Concept & data drift", "Synthetic data risks", "Ongoing performance monitoring"],
            3.0,
        ),
        (
            "GenAI and Agentic AI Governance & Assessment Methods",
            "Emerging controls for LLMs, RAG, and autonomous agents: hallucination testing, red-teaming, guardrails, tool-use permissions, and human sign-off.",
            ["LLM evaluation & red-teaming", "Hallucination & grounding controls", "Agentic permissions & kill switches", "Continuous guardrails"],
            3.0,
        ),
    ],
    "case-studies-and-practitioner-perspectives-optional": [
        (
            "Case Study: Investment Returns & Macroeconomic Forecasting",
            "Applying ML feature engineering and time-series validation to asset return prediction and macro forecasting without look-ahead bias.",
            ["Walk-forward validation", "Look-ahead bias", "Signal-to-noise in finance"],
            1.5,
        ),
        (
            "Case Study: Credit Scoring, Loan Defaults & Mortgage Prepayments",
            "ML in consumer lending, PD/prepayment modeling, explainability for adverse action notices, and fair lending audits.",
            ["Adverse action explainability", "Fair lending compliance", "Non-linear credit risk"],
            1.5,
        ),
        (
            "Case Study: Market Risk Management & Practitioner Perspectives",
            "Using AI/ML in VaR/stress testing, anomaly detection, and model governance lessons from senior risk practitioners.",
            ["Stress testing", "Regime shifts", "Practitioner governance takeaways"],
            1.5,
        ),
    ],
}

_TOOLS_CHAPTER_DETAILS: dict[str, tuple[str, list[str], float]] = {
    "introduction to tools and techniques": (
        "Foundational workflow of data preparation, feature engineering, train/validation/test splitting, and selecting appropriate AI/ML methods.",
        ["CRISP-DM / ML pipeline", "Feature scaling & encoding", "Bias-variance intuition"],
        2.0,
    ),
    "unsupervised learning": (
        "Clustering (k-means, hierarchical, DBSCAN), dimensionality reduction (PCA, t-SNE, UMAP), and anomaly detection without labeled targets.",
        ["K-means & hierarchical clustering", "PCA variance explained", "Anomaly & fraud detection"],
        2.5,
    ),
    "supervised learning – econometric techniques": (
        "OLS regression, logistic/probit regression, regularization (Ridge, Lasso, Elastic Net), and time-series econometric foundations.",
        ["OLS assumptions", "Logistic regression & odds", "L1/L2 regularization", "Stationarity"],
        2.5,
    ),
    "supervised learning – machine learning techniques": (
        "Decision trees, Random Forests, Gradient Boosted Trees (XGBoost/LightGBM), Support Vector Machines, and neural networks.",
        ["Bagging vs. boosting", "SVM margins & kernels", "Neural network architectures", "Hyperparameter tuning"],
        3.0,
    ),
    "semi-supervised learning": (
        "Combining small labeled datasets with large unlabeled corpora via self-training, consistency regularization, and graph-based methods.",
        ["Pseudo-labeling", "Low-density separation", "Label scarcity risks"],
        2.0,
    ),
    "reinforcement learning": (
        "Markov Decision Processes, states, actions, rewards, exploration vs. exploitation, Q-learning, policy gradients, and RLHF.",
        ["MDP & Bellman intuition", "Exploration vs. exploitation", "Reward hacking risk", "RLHF"],
        2.5,
    ),
    "supervised learning – model estimation": (
        "Maximum likelihood, gradient descent/SGD, loss functions (MSE, cross-entropy), cross-validation, and preventing overfitting.",
        ["Gradient descent", "Loss functions", "K-fold & time-series CV", "Data leakage prevention"],
        2.5,
    ),
    "supervised learning – model performance evaluation": (
        "Classification metrics (precision, recall, F1, ROC-AUC, PR-AUC), regression metrics (RMSE, MAE, R2), calibration, and stability tests.",
        ["Confusion matrix & ROC-AUC", "Probability calibration", "Backtesting & PSI", "Class imbalance"],
        2.5,
    ),
    "natural language processing": (
        "Tokenization, TF-IDF, word embeddings (Word2Vec/GloVe), attention mechanisms, sentiment/entity extraction on financial text.",
        ["Tokenization & embeddings", "Self-attention", "Financial NLP tasks", "Context limits"],
        2.5,
    ),
    "genai and llms": (
        "Transformer decoders, pretraining & fine-tuning (SFT, LoRA, RLHF), prompting, Retrieval-Augmented Generation (RAG), and diffusion models.",
        ["Transformer architecture", "RAG vs. fine-tuning", "Temperature & sampling", "Hallucination mechanics"],
        3.0,
    ),
    "introduction to agentic ai": (
        "Autonomous AI systems with planning, memory, tool calling, multi-agent coordination, and their amplified operational/governance risks.",
        ["ReAct & tool-use loops", "Memory & orchestration", "Cascading agent errors", "Human oversight"],
        2.5,
    ),
}


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


class GarpRaiExtractor:
    """Extracts the official GARP RAI curriculum, exam logistics, and study info from garp.org/rai."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config

    def _fetch_soup(self, url: str) -> BeautifulSoup:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "lxml")

    def extract_from_web(self) -> CurriculumSnapshot:
        """Fetch live GARP RAI pages or load the 2027 FRM catalog and save snapshot."""
        if self.config.program in ("frm-part1", "frm-part2"):
            snapshot = build_frm_snapshot(self.config.program, self.config.timezone_name)
            self.save_snapshot(snapshot)
            return snapshot

        soups: dict[str, BeautifulSoup] = {}
        for url in RAI_URLS:
            soups[url] = self._fetch_soup(url)

        modules = self._parse_curriculum_modules(soups["https://www.garp.org/rai/program-exam"])
        exam_logistics = self._parse_exam_logistics(
            overview_soup=soups["https://www.garp.org/rai"],
            study_soup=soups["https://www.garp.org/rai/study-materials"],
            logistics_soup=soups["https://www.garp.org/rai/exam-logistics"],
            faq_soup=soups["https://www.garp.org/rai/frequently-asked-questions"],
        )
        units = self._build_study_units(modules)

        snapshot = CurriculumSnapshot(
            source_urls=RAI_URLS,
            extracted_at=datetime.now(self.config.tz).isoformat(),
            modules=modules,
            units=units,
            exam_logistics=exam_logistics,
        )
        self.save_snapshot(snapshot)
        return snapshot

    def _parse_curriculum_modules(self, soup: BeautifulSoup) -> list[CurriculumModule]:
        """Parse the m_garp_accordion curriculum section on /rai/program-exam."""
        accordion = soup.select_one("div.m_garp_accordion")
        if not accordion:
            raise ValueError("Could not locate curriculum accordion (div.m_garp_accordion) on /rai/program-exam")

        modules: list[CurriculumModule] = []
        top_items = accordion.find_all("li", recursive=True)
        # Filter to top-level accordion entries that own a toggle button
        idx = 0
        for li in top_items:
            btn = li.find("button", recursive=False)
            if not btn:
                continue
            idx += 1
            title = _clean_text(btn.get_text(" ", strip=True))
            mod_id = _slugify(title)
            body_div = li.find("div", recursive=False)
            paragraphs = []
            chapters: list[str] = []
            if body_div:
                for p in body_div.find_all("p", recursive=True):
                    # Exclude paragraphs nested inside chapter <ul> lists
                    if p.find_parent("ul") and p.find_parent("ul") != body_div.find("ul"):
                        pass
                    if not p.find_parent("li"):
                        txt = _clean_text(p.get_text(" ", strip=True))
                        if txt:
                            paragraphs.append(txt)
                nested_ul = body_div.find("ul")
                if nested_ul:
                    chapters = [_clean_text(c.get_text(" ", strip=True)) for c in nested_ul.find_all("li") if _clean_text(c.get_text(" ", strip=True))]

            is_optional = "optional" in title.lower()
            weight = 0.0 if is_optional else (0.35 if "tools" in title.lower() else 0.1625)
            modules.append(
                CurriculumModule(
                    module_id=mod_id,
                    order_index=idx,
                    title=title,
                    description=" ".join(paragraphs),
                    chapters=chapters,
                    is_optional=is_optional,
                    exam_focus_weight=weight,
                )
            )
        return modules

    def _parse_exam_logistics(
        self,
        overview_soup: BeautifulSoup,
        study_soup: BeautifulSoup,
        logistics_soup: BeautifulSoup,
        faq_soup: BeautifulSoup,
    ) -> ExamLogistics:
        overview_text = _clean_text(overview_soup.get_text(" ", strip=True))
        q_count = 80 if "80 equally weighted" in overview_text or "80" in overview_text else 80
        dur_hours = 4.0 if "four hours" in overview_text.lower() else 4.0

        windows: list[dict[str, str]] = []
        seen_windows: set[str] = set()
        for tbl in logistics_soup.find_all("table"):
            cells = [_clean_text(td.get_text(" ", strip=True)) for td in tbl.find_all(["th", "td"])]
            joined = " | ".join(c for c in cells if c)
            if any(m in joined for m in ["Apr.", "Oct.", "2027", "2026"]) and joined not in seen_windows:
                seen_windows.add(joined)
                windows.append({"summary": joined})

        study_resources: list[dict[str, str]] = []
        for a in study_soup.find_all("a", href=True):
            label = _clean_text(a.get_text(" ", strip=True))
            href = a["href"]
            if any(k in label.lower() for k in ["candidate guide", "errata", "study", "epp", "afi"]):
                full_url = href if href.startswith("http") else f"https://www.garp.org{href}"
                study_resources.append({"title": label, "url": full_url})

        # Deduplicate study resources
        dedup_res: list[dict[str, str]] = []
        seen_urls: set[str] = set()
        for res in study_resources:
            if res["url"] not in seen_urls:
                seen_urls.add(res["url"])
                dedup_res.append(res)

        faqs: list[dict[str, str]] = []
        faq_acc = faq_soup.select_one("div.m_garp_accordion")
        if faq_acc:
            for li in faq_acc.find_all("li"):
                btn = li.find("button", recursive=False)
                if not btn:
                    continue
                q = _clean_text(btn.get_text(" ", strip=True))
                ans_div = li.find("div", recursive=False)
                a_txt = _clean_text(ans_div.get_text(" ", strip=True)) if ans_div else ""
                if q and a_txt:
                    faqs.append({"question": q, "answer": a_txt})

        return ExamLogistics(
            question_count=q_count,
            duration_hours=dur_hours,
            scoring_format="Pass/Fail with quartile performance breakdown (4-6 weeks post-window)",
            windows=windows,
            study_resources=dedup_res,
            faqs=faqs[:15],
        )

    def _build_study_units(self, modules: list[CurriculumModule]) -> list[StudyUnit]:
        """Expand extracted modules and chapters into schedulable StudyUnit items."""
        units: list[StudyUnit] = []
        unit_counter = 0

        for mod in modules:
            if mod.chapters:
                for ch in mod.chapters:
                    unit_counter += 1
                    ch_key = ch.lower().strip()
                    summary, concepts, hours = _TOOLS_CHAPTER_DETAILS.get(
                        ch_key,
                        (f"Deep dive into {ch} within {mod.title}.", [ch], 2.5),
                    )
                    units.append(
                        StudyUnit(
                            unit_id=f"u{unit_counter:02d}-{_slugify(ch)[:32]}",
                            module_id=mod.module_id,
                            module_title=mod.title,
                            order_index=unit_counter,
                            title=ch,
                            summary=summary,
                            key_concepts=concepts,
                            learning_objectives=[
                                f"Explain the core mechanics and use cases of {ch}.",
                                f"Evaluate risks, assumptions, and validation considerations for {ch}.",
                                f"Apply {ch} concepts to financial and enterprise risk scenarios.",
                            ],
                            estimated_hours=hours,
                            is_optional=mod.is_optional,
                        )
                    )
            else:
                subtopics = _MODULE_SUBTOPICS.get(mod.module_id)
                if subtopics:
                    for title, summary, concepts, hours in subtopics:
                        unit_counter += 1
                        units.append(
                            StudyUnit(
                                unit_id=f"u{unit_counter:02d}-{_slugify(title)[:32]}",
                                module_id=mod.module_id,
                                module_title=mod.title,
                                order_index=unit_counter,
                                title=title,
                                summary=summary,
                                key_concepts=concepts,
                                learning_objectives=[
                                    f"Define key terminology and frameworks in {title}.",
                                    f"Identify failure modes and risk controls relevant to {title}.",
                                ],
                                estimated_hours=hours,
                                is_optional=mod.is_optional,
                            )
                        )
                else:
                    unit_counter += 1
                    units.append(
                        StudyUnit(
                            unit_id=f"u{unit_counter:02d}-{mod.module_id[:32]}",
                            module_id=mod.module_id,
                            module_title=mod.title,
                            order_index=unit_counter,
                            title=mod.title,
                            summary=mod.description,
                            key_concepts=[mod.title],
                            learning_objectives=[f"Master the core concepts of {mod.title}."],
                            estimated_hours=3.0,
                            is_optional=mod.is_optional,
                        )
                    )
        return units

    def save_snapshot(self, snapshot: CurriculumSnapshot) -> None:
        self.config.ensure_dirs()
        self.config.curriculum_path.write_text(
            snapshot.model_dump_json(indent=2),
            encoding="utf-8",
        )

    def load_snapshot(self) -> CurriculumSnapshot | None:
        if not self.config.curriculum_path.exists():
            return None
        data = json.loads(self.config.curriculum_path.read_text(encoding="utf-8"))
        return CurriculumSnapshot.model_validate(data)

    def get_or_extract(self, force_refresh: bool = False) -> CurriculumSnapshot:
        if not force_refresh:
            existing = self.load_snapshot()
            if existing is not None:
                return existing
        return self.extract_from_web()


class LocalMaterialsIngestor:
    """Ingests local PDF, Markdown, and text study materials and aligns chunks to RAI units."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config

    def ingest(self, snapshot: CurriculumSnapshot, extra_paths: Iterable[Path] | None = None) -> MaterialsIndex:
        """Scan materials/ (and optional extra paths), extract text, and map chunks to curriculum units."""
        self.config.ensure_dirs()
        candidates: list[Path] = []
        for pattern in ("*.pdf", "*.md", "*.txt"):
            candidates.extend(sorted(self.config.materials_dir.glob(pattern)))
        if extra_paths:
            for p in extra_paths:
                if p.exists() and p.is_file():
                    candidates.append(p)

        # Ignore README.md inside materials/
        candidates = [p for p in candidates if p.name.lower() != "readme.md"]

        file_hashes: dict[str, str] = {}
        chunks: list[MaterialChunk] = []

        for path in candidates:
            raw_bytes = path.read_bytes()
            file_hashes[path.name] = hashlib.sha256(raw_bytes).hexdigest()[:16]
            if path.suffix.lower() == ".pdf":
                pages = self._read_pdf_pages(path)
            else:
                pages = [(1, path.read_text(encoding="utf-8", errors="ignore"))]

            for page_num, page_text in pages:
                for sub_idx, chunk_text in enumerate(self._split_chunks(page_text), start=1):
                    mod_id, unit_id = self._match_curriculum(chunk_text, snapshot)
                    los = self._extract_learning_objectives(chunk_text)
                    chunks.append(
                        MaterialChunk(
                            chunk_id=f"{path.stem}-p{page_num}-c{sub_idx}",
                            source_file=path.name,
                            page_number=page_num,
                            matched_module_id=mod_id,
                            matched_unit_id=unit_id,
                            text=chunk_text,
                            learning_objectives_found=los,
                        )
                    )

        index = MaterialsIndex(
            updated_at=datetime.now(self.config.tz).isoformat(),
            files=file_hashes,
            chunks=chunks,
        )
        self.config.materials_index_path.write_text(index.model_dump_json(indent=2), encoding="utf-8")
        return index

    def load_index(self) -> MaterialsIndex | None:
        if not self.config.materials_index_path.exists():
            return None
        return MaterialsIndex.model_validate_json(self.config.materials_index_path.read_text(encoding="utf-8"))

    def retrieve_for_unit(self, unit: StudyUnit, limit: int = 3) -> list[MaterialChunk]:
        """Return the most relevant local study chunks for a given StudyUnit."""
        index = self.load_index()
        if not index or not index.chunks:
            return []

        scored: list[tuple[int, MaterialChunk]] = []
        keywords = {
            w.lower()
            for w in re.findall(r"[A-Za-z0-9]{4,}", f"{unit.title} {' '.join(unit.key_concepts)}")
        }
        for chunk in index.chunks:
            score = 0
            if chunk.matched_unit_id == unit.unit_id:
                score += 10
            elif chunk.matched_module_id == unit.module_id:
                score += 4
            lower_text = chunk.text.lower()
            score += sum(1 for kw in keywords if kw in lower_text)
            if score > 0:
                scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [c for _, c in scored[:limit]]

    @staticmethod
    def _read_pdf_pages(path: Path) -> list[tuple[int, str]]:
        reader = PdfReader(str(path))
        pages: list[tuple[int, str]] = []
        for i, page in enumerate(reader.pages, start=1):
            txt = _clean_text(page.extract_text() or "")
            if txt:
                pages.append((i, txt))
        return pages

    @staticmethod
    def _split_chunks(text: str, max_chars: int = 1200, overlap: int = 150) -> list[str]:
        cleaned = _clean_text(text)
        if not cleaned:
            return []
        if len(cleaned) <= max_chars:
            return [cleaned]
        out: list[str] = []
        start = 0
        while start < len(cleaned):
            end = min(len(cleaned), start + max_chars)
            out.append(cleaned[start:end])
            if end == len(cleaned):
                break
            start = max(0, end - overlap)
        return out

    @staticmethod
    def _extract_learning_objectives(text: str) -> list[str]:
        matches = re.findall(
            r"(?:Learning Objective[s]?|LO\s*\d*[:.\-])\s*([^.;\n]{15,180})",
            text,
            flags=re.IGNORECASE,
        )
        return [_clean_text(m) for m in matches[:5]]

    @staticmethod
    def _match_curriculum(text: str, snapshot: CurriculumSnapshot) -> tuple[str | None, str | None]:
        lower = text.lower()
        best_unit: StudyUnit | None = None
        best_score = 0
        for unit in snapshot.units:
            terms = [unit.title.lower(), *[c.lower() for c in unit.key_concepts]]
            score = sum(3 if t in lower else 0 for t in terms)
            for word in re.findall(r"[a-z]{5,}", unit.title.lower()):
                if word in lower:
                    score += 1
            if score > best_score:
                best_score = score
                best_unit = unit

        if best_unit and best_score >= 2:
            return best_unit.module_id, best_unit.unit_id

        best_mod_id: str | None = None
        best_mod_score = 0
        for mod in snapshot.modules:
            score = sum(1 for w in re.findall(r"[a-z]{5,}", mod.title.lower()) if w in lower)
            if score > best_mod_score:
                best_mod_score = score
                best_mod_id = mod.module_id
        return best_mod_id, None
