"""AI study material synthesizer, exam-style quizzer, and flashcard generator."""

from __future__ import annotations

import json
import os
from typing import Any

import requests

from .config import AgentConfig
from .extractor import LocalMaterialsIngestor
from .models import DailyPlanEntry, Flashcard, QuizQuestion, ResourceLink, StudyBundle, StudyUnit

# Curated domain-accurate knowledge bank so the agent produces high-value RAI study
# guides, MCQs, and flashcards out-of-the-box even when no external LLM API key is set.
_CURATED_KNOWLEDGE: dict[str, dict[str, Any]] = {
    "history": {
        "risk": "Early symbolic systems struggled with brittle rules in open-ended environments, whereas modern deep learning introduces opacity, massive data dependencies, and scale-driven governance risks.",
        "mcq": (
            "Which shift best explains why modern AI deployments require model risk controls beyond traditional rule-based software QA?",
            [
                "Rule-based systems never require validation documentation",
                "Statistical and deep learning models learn probabilistic patterns from data, creating opacity, data drift, and emergent failure modes",
                "Modern AI models cannot run on cloud infrastructure",
                "Symbolic AI systems automatically guarantee algorithmic fairness",
            ],
            1,
            "Unlike deterministic rule engines, ML/DL models infer behavior from training data, introducing opacity, sensitivity to distribution shift, and unintended biases.",
        ),
    },
    "unsupervised": {
        "risk": "Unsupervised models lack ground-truth labels, making objective validation harder and increasing sensitivity to scaling, distance metrics, and spurious clusters.",
        "mcq": (
            "A bank uses k-means clustering on unscaled customer income ($) and account age (years). Why will clustering results be distorted?",
            [
                "K-means cannot handle numeric variables",
                "Euclidean distance will be dominated by the larger-magnitude income feature unless features are standardized",
                "PCA must always be run before k-means",
                "K-means automatically drops correlated features",
            ],
            1,
            "Distance-based clustering like k-means is scale-sensitive; features on larger numerical scales dominate distance calculations without standardization.",
        ),
    },
    "econometric": {
        "risk": "Econometric models offer strong interpretability, but multicollinearity, omitted variable bias, heteroscedasticity, or non-stationary financial series invalidate naive inference.",
        "mcq": (
            "In credit risk modeling, when comparing Lasso (L1) and Ridge (L2) regularization, which statement is accurate?",
            [
                "Ridge drives weak feature coefficients to exactly zero for automatic feature selection",
                "Lasso (L1) can shrink some coefficients to exactly zero, aiding sparse feature selection, while Ridge (L2) shrinks correlated coefficients proportionally",
                "Both L1 and L2 eliminate the need for out-of-sample validation",
                "Regularization increases model variance to reduce bias",
            ],
            1,
            "L1 penalty promotes sparsity (zeroing out coefficients), whereas L2 shrinks coefficients smoothly toward zero without exact elimination.",
        ),
    },
    "machine learning": {
        "risk": "Tree ensembles and neural networks capture non-linear interactions effectively but risk overfitting noisy financial data and require post-hoc explainability.",
        "mcq": (
            "How do Random Forests and Gradient Boosted Trees (e.g., XGBoost) fundamentally differ in how they reduce error?",
            [
                "Random Forests train deep trees sequentially on residuals; boosting trains independent trees in parallel",
                "Random Forests average independent bootstrapped trees in parallel to reduce variance, while boosting trains sequential trees on prior errors to reduce bias",
                "Random Forests only work for regression, whereas boosting only works for classification",
                "Gradient Boosted Trees require no hyperparameter tuning",
            ],
            1,
            "Bagging (Random Forest) reduces variance via parallel independent trees; boosting reduces bias by sequentially fitting new trees to residual errors.",
        ),
    },
    "semi-supervised": {
        "risk": "Pseudo-labeling on unverified unlabeled records can amplify initial model bias and reinforce confident errors across iterations (confirmation bias).",
        "mcq": (
            "What is the primary model risk when applying self-training / pseudo-labeling in fraud detection with scarce verified labels?",
            [
                "High-confidence false predictions get added as 'ground truth', compounding errors and bias",
                "Unlabeled data eliminates the need for a held-out test set",
                "Semi-supervised learning guarantees higher precision than supervised learning",
                "Pseudo-labels cannot be used with tree models",
            ],
            0,
            "If the initial classifier is miscalibrated or biased, confident mistakes become pseudo-labels and amplify errors in subsequent training rounds.",
        ),
    },
    "reinforcement": {
        "risk": "RL agents optimizing misspecified rewards can engage in reward hacking, unsafe exploration in live markets, or unstable policy behavior under regime change.",
        "mcq": (
            "An algorithmic trading RL agent maximizes short-term PnL without a drawdown penalty and takes extreme tail-risk leverage. Which RL risk is this?",
            [
                "Vanishing gradient",
                "Reward misspecification / reward hacking",
                "Label leakage",
                "Covariate shift in k-means",
            ],
            1,
            "Reward hacking occurs when an RL agent exploits flaws or omissions in the reward function rather than achieving the intended risk-adjusted objective.",
        ),
    },
    "estimation": {
        "risk": "Random k-fold cross-validation on financial time series leaks future information into training folds; walk-forward / purged CV is essential.",
        "mcq": (
            "Why is standard random k-fold cross-validation generally inappropriate for forecasting quarterly corporate default rates?",
            [
                "It requires too much memory for logistic regression",
                "Random shuffling leaks future macro regimes into past training folds, causing look-ahead bias and overly optimistic performance",
                "Cross-validation only applies to unsupervised models",
                "K-fold CV cannot compute RMSE",
            ],
            1,
            "Time-series forecasting requires chronological (expanding or rolling window) validation to prevent temporal data leakage.",
        ),
    },
    "performance": {
        "risk": "Accuracy is misleading under severe class imbalance (e.g., 1% fraud/default); precision-recall curves, calibration, and Population Stability Index (PSI) are critical.",
        "mcq": (
            "In a fraud detection dataset where only 0.5% of transactions are fraudulent, which evaluation approach is most informative?",
            [
                "Overall classification accuracy alone",
                "Precision-Recall AUC, recall at fixed false-positive cost, and probability calibration",
                "R-squared on predicted class labels",
                "Training-set accuracy",
            ],
            1,
            "Under extreme class imbalance, a trivial 'all non-fraud' classifier gets 99.5% accuracy; PR-AUC, cost-weighted confusion metrics, and calibration assess real utility.",
        ),
    },
    "natural language": {
        "risk": "Financial NLP models can misread domain-specific negation, sarcasm, or evolving jargon, and embedding spaces may encode historical social biases.",
        "mcq": (
            "What advantage do contextual transformer embeddings have over static word embeddings (like Word2Vec) in financial filings analysis?",
            [
                "They ignore word order completely",
                "Self-attention produces context-dependent representations so polysemous terms (e.g., 'default' or 'hedge') are disambiguated by surrounding text",
                "They require zero tokenization",
                "They cannot process long sentences",
            ],
            1,
            "Static embeddings assign one vector per word type regardless of context, whereas attention-based models compute token representations conditioned on context.",
        ),
    },
    "genai": {
        "risk": "LLMs suffer from hallucinations, non-determinism, prompt injection, training-data copyright/privacy leakage, and stale parametric knowledge.",
        "mcq": (
            "When a financial institution needs an LLM to cite internal compliance policies accurately without retraining weights, which architecture directly mitigates hallucination?",
            [
                "Raising sampling temperature to 1.5",
                "Retrieval-Augmented Generation (RAG) grounding answers in verified retrieved policy passages with citations",
                "Removing system prompts",
                "Switching from float16 to int8 quantization",
            ],
            1,
            "RAG retrieves authoritative external documents at inference time and grounds generation in verified context, reducing unsupported fabrications.",
        ),
    },
    "agentic": {
        "risk": "Agentic AI compounds LLM risks with autonomous tool execution, multi-step error cascading, indirect prompt injection, and unauthorized state changes.",
        "mcq": (
            "Why do Agentic AI workflows require stricter runtime controls than single-turn chat LLMs?",
            [
                "Agents never use external tools or APIs",
                "Autonomous planning and tool-calling loops can execute irreversible actions, propagate errors across steps, and be hijacked by untrusted tool outputs",
                "Agents are strictly deterministic",
                "Agentic AI eliminates model risk validation requirements",
            ],
            1,
            "Because agents read untrusted environments and invoke external tools/APIs across multiple steps, least-privilege permissions, sandboxing, and human-in-the-loop approvals are vital.",
        ),
    },
    "fairness": {
        "risk": "Removing protected attributes ('fairness through unawareness') fails when correlated proxies (e.g., ZIP code) remain; mathematical fairness definitions can also conflict.",
        "mcq": (
            "A lending model removes 'gender' and 'race' from its inputs, yet produces disparate approval rates across demographic groups. What is this phenomenon?",
            [
                "Proxy / indirect discrimination via correlated features (e.g., postcode or occupation)",
                "Gradient explosion",
                "Underfitting",
                "Adversarial evasion",
            ],
            0,
            "Fairness through unawareness fails when non-protected features act as strong proxies for protected attributes.",
        ),
    },
    "explainability": {
        "risk": "Post-hoc explainers like SHAP and LIME provide local approximations that can disagree or be unstable under correlated features, creating false confidence.",
        "mcq": (
            "Which statement best distinguishes global interpretability from local explainability?",
            [
                "Global interpretability explains overall feature behavior across the entire model, while local explainability explains why a single specific prediction was made",
                "Local explainability only applies to linear regression",
                "Global interpretability is only available via LIME",
                "They are identical terms in model risk management",
            ],
            0,
            "Global methods summarize overall model logic/feature importance; local methods (e.g., single-instance SHAP/LIME) explain an individual decision such as an adverse credit notice.",
        ),
    },
    "autonomy": {
        "risk": "Automation bias causes human reviewers to rubber-stamp AI recommendations without independent verification, eroding genuine human oversight.",
        "mcq": (
            "A credit officer is legally designated as 'human-in-the-loop' for AI loan rejections, yet approves 99.8% of model outputs in under 3 seconds. What risk undermines this control?",
            [
                "Automation bias / rubber-stamping degrading meaningful human oversight",
                "Data sparsity",
                "Reward hacking",
                "Vanishing gradients",
            ],
            0,
            "Effective human oversight requires cognitive engagement, authority, and time; automation bias turns human-in-the-loop into nominal compliance theater.",
        ),
    },
    "systemic": {
        "risk": "Widespread reliance on identical foundation models or correlated signals can trigger synchronized market sell-offs, vendor concentration risk, and herding.",
        "mcq": (
            "If dozens of asset managers rely on the same third-party foundation model API for macro sentiment signals, which macro-level risk increases?",
            [
                "Concentration risk and correlated/herding market behavior during stress",
                "Over-diversification of model architectures",
                "Elimination of third-party vendor risk",
                "Perfect market liquidity",
            ],
            0,
            "Shared model monoculture creates correlated reactions to shocks and acute concentration/operational dependency on a single provider.",
        ),
    },
    "ethical": {
        "risk": "High-level ethics statements fail when firms lack enforceable accountability, clear escalation paths, and incentives aligned with safety.",
        "mcq": (
            "Which organizational governance structure aligns AI oversight with traditional banking risk management?",
            [
                "Assigning both model development and independent validation to the same engineering team",
                "The Three Lines of Defense: business/developers (1st), independent risk & model validation (2nd), and internal audit (3rd)",
                "Delegating all ethics sign-off exclusively to marketing",
                "Skipping validation for vendor-supplied models",
            ],
            1,
            "The Three Lines of Defense separates model builders from independent risk challenge/validation and independent audit assurance.",
        ),
    },
    "governance": {
        "risk": "Governance gaps arise when AI models bypass the firm's model inventory ('shadow AI'), lack drift thresholds, or use unvetted third-party training data.",
        "mcq": (
            "Under comprehensive AI model risk governance, what should trigger an out-of-cycle model re-validation?",
            [
                "Significant data/concept drift, material performance degradation, or a change in intended business use",
                "A minor change to the UI color theme",
                "Zero customer complaints over a quarter",
                "Re-running the exact same static test set with identical data",
            ],
            0,
            "Material changes in input distributions (PSI/drift), performance decay, or scope expansion invalidate original validation assumptions and require re-validation.",
        ),
    },
    "building blocks": {
        "risk": "Confusing expected loss (priced into margins/provisions) with unexpected loss (requires economic capital) leads to undercapitalized tail exposures.",
        "mcq": (
            "In enterprise risk management, how are Expected Loss (EL) and Unexpected Loss (UL) treated financially?",
            [
                "EL is covered by pricing and loan-loss reserves, whereas UL is absorbed by economic and regulatory capital",
                "Both EL and UL are ignored until default occurs",
                "UL is always smaller than EL in credit portfolios",
                "Capital is held exclusively for Expected Loss",
            ],
            0,
            "Expected loss is an anticipated cost covered through provisions and pricing; capital buffers absorb unexpected volatility (UL).",
        ),
    },
    "capm": {
        "risk": "Relying solely on CAPM single-factor beta misses size, value, liquidity, and credit-spread factor exposures during market stress.",
        "mcq": (
            "Which performance metric divides excess portfolio return above the risk-free rate by systematic beta rather than total standard deviation?",
            [
                "Sharpe ratio",
                "Treynor performance index",
                "Tracking error",
                "Sortino ratio",
            ],
            1,
            "Treynor uses systematic beta in the denominator ((Rp - Rf) / beta_p), whereas Sharpe uses total volatility.",
        ),
    },
    "probability": {
        "risk": "Assuming independence when events are only conditionally independent—or misapplying priors—distorts Bayesian default and fraud inference.",
        "mcq": (
            "Under Bayes' rule, how does a low base rate (prior probability of default) affect the posterior probability given a noisy warning signal?",
            [
                "Even with high test sensitivity, a very low base rate causes many false positives unless false-positive rate is near zero",
                "The prior probability cancels out completely",
                "Posterior probability always equals test sensitivity",
                "Base rates only matter for continuous distributions",
            ],
            0,
            "By Bayes' theorem, P(D|+) = P(+|D)P(D) / P(+); rare events require considering the base rate to avoid the base-rate fallacy.",
        ),
    },
    "futures": {
        "risk": "Basis risk arises when the spot asset price and futures price do not converge perfectly at the hedge horizon or when cross-hedging mismatched assets.",
        "mcq": (
            "When hedging an exposure with futures contracts using minimum-variance hedge ratio h*, what does 'tailing the hedge' adjust for?",
            [
                "Daily marking-to-market interest effects on futures variation margin vs. forward settlement",
                "Eliminating all basis risk completely",
                "Converting an American option to European",
                "Removing exchange initial margin requirements",
            ],
            0,
            "Tailing adjusts the hedge ratio by the spot-to-futures value ratio (N* = h* * V_A / V_F) to account for daily futures settlement.",
        ),
    },
    "options": {
        "risk": "Dynamic delta hedging breaks down under large price jumps (gamma risk) and stochastic volatility changes (vega risk).",
        "mcq": (
            "A trader holds a short call option position and maintains delta-neutrality by trading the underlying stock. Which Greek measures the sensitivity of delta to stock price moves that forces frequent rebalancing?",
            [
                "Rho",
                "Gamma",
                "Theta",
                "Vega",
            ],
            1,
            "Gamma is the second derivative of option value with respect to underlying price (rate of change of delta); high gamma creates rebalancing/jump risk.",
        ),
    },
    "var": {
        "risk": "VaR violates subadditivity for skewed/fat-tailed portfolios and says nothing about loss severity beyond the confidence threshold.",
        "mcq": (
            "Why is Expected Shortfall (ES) considered a coherent risk measure whereas Value-at-Risk (VaR) is not?",
            [
                "ES satisfies subadditivity (diversification cannot increase measured risk) and captures average tail loss beyond the quantile",
                "VaR can never be calculated via historical simulation",
                "ES ignores extreme tail observations",
                "VaR always exceeds Expected Shortfall at the same confidence level",
            ],
            0,
            "VaR can violate subadditivity for non-elliptical or discontinuous payoffs, whereas ES averages losses in the tail and satisfies all coherence axioms.",
        ),
    },
    "duration": {
        "risk": "Duration alone understates bond price gains when yields fall and overstates losses when yields rise unless positive convexity is included.",
        "mcq": (
            "For a fixed-income portfolio exposed to non-parallel yield-curve twists (steepening/flattening), which hedging metric improves upon parallel DV01?",
            [
                "Key Rate 01 (KR01) and PCA factor hedging",
                "Macaulay duration alone",
                "Sharpe ratio",
                "Historical beta to equities",
            ],
            0,
            "KR01 and PCA factor sensitivities capture localized and non-parallel shifts across maturity buckets that single-factor DV01 misses.",
        ),
    },
    "credit": {
        "risk": "Wrong-way risk occurs when counterparty exposure increases precisely when the counterparty's credit quality deteriorates.",
        "mcq": (
            "A bank buys put protection on a corporate borrower's equity from a subsidiary of that same borrower. What counterparty risk is present?",
            [
                "Right-way risk",
                "Specific wrong-way risk",
                "Settlement-only risk",
                "Liquidity black hole",
            ],
            1,
            "Exposure rises exactly as the reference/counterparty credit deteriorates due to a legal/economic link—classic specific wrong-way risk.",
        ),
    },
    "basel": {
        "risk": "Under Basel III final reforms, internal IRB models cannot push total risk-weighted assets below the 72.5% standardized output floor.",
        "mcq": (
            "Under the Basel III Standardized Measurement Approach (SMA) for operational risk, what two components determine operational risk capital?",
            [
                "Business Indicator Component (BIC) multiplied by the Internal Loss Multiplier (ILM)",
                "Value-at-Risk multiplied by 3",
                "Gross income times 15% only",
                "Tier 1 capital divided by RWA",
            ],
            0,
            "SMA replaces BIA/SA/AMA with a standardized BIC scaled by the firm's historical loss experience via the Internal Loss Multiplier (ILM).",
        ),
    },
    "liquidity": {
        "risk": "Endogenous liquidity black holes emerge when mark-to-market stop-losses and margin calls force synchronized fire sales across leveraged participants.",
        "mcq": (
            "In Basel III liquidity regulation, what does the Liquidity Coverage Ratio (LCR) require?",
            [
                "High-Quality Liquid Assets (HQLA) >= 100% of total net cash outflows over a 30-day stress scenario",
                "Available stable funding >= 100% of required stable funding over 1 year",
                "Total capital >= 8% of risk-weighted assets",
                "Zero reliance on repo funding",
            ],
            0,
            "LCR covers 30-day short-term liquidity stress (HQLA / Net 30-day Outflows >= 100%), while NSFR addresses the 1-year structural funding horizon.",
        ),
    },
    "current issues": {
        "risk": "Shared foundation-model providers in capital markets create third-party concentration, synchronized herding, and cyber/misalignment vulnerabilities.",
        "mcq": (
            "According to FSB (Nov 2024) and IMF (Oct 2024) analyses of AI in financial markets, which channel poses a key macro-financial stability concern?",
            [
                "Third-party AI provider concentration and correlated model reactions amplifying market volatility",
                "Complete elimination of cyber risk",
                "Lower trading volumes eliminating all liquidity risk",
                "Guaranteed elimination of model risk",
            ],
            0,
            "FSB and IMF highlight third-party concentration, correlated algorithmic strategies, cyber risks, and model opacity as systemic AI vulnerabilities.",
        ),
    },
}


def _match_curated_entry(unit: StudyUnit) -> dict[str, Any]:
    haystack = f"{unit.title} {unit.module_title} {unit.summary}".lower()
    if unit.module_id.startswith("frm"):
        for key in (
            "current issues", "building blocks", "capm", "probability", "futures",
            "options", "duration", "basel", "liquidity", "credit", "var",
        ):
            if key in haystack:
                return _CURATED_KNOWLEDGE[key]
        if "market risk" in haystack:
            return _CURATED_KNOWLEDGE["var"]
        if "operational" in haystack:
            return _CURATED_KNOWLEDGE["basel"]
        if "investment" in haystack:
            return _CURATED_KNOWLEDGE["capm"]
        return _CURATED_KNOWLEDGE["building blocks"]
    for key, payload in _CURATED_KNOWLEDGE.items():
        if key in haystack:
            return payload
    return _CURATED_KNOWLEDGE["governance"]


def _curated_resources_for_unit(unit: StudyUnit) -> tuple[list[ResourceLink], list[ResourceLink]]:
    """Return verified official study material links and YouTube explainer links for a unit."""
    is_frm = unit.module_id.startswith("frm")
    if is_frm:
        study_links = [
            ResourceLink(title="GARP FRM Study Materials & Practice Exams", url="https://www.garp.org/frm/study-materials", kind="official"),
            ResourceLink(title="2027 FRM Candidate Guide", url="https://www.garp.org/landing/frm-candidate-guide", kind="official"),
            ResourceLink(title="GARP FRM Exam Logistics & 2027 Dates", url="https://www.garp.org/frm/exam-logistics", kind="official"),
        ]
        youtube_links = [
            ResourceLink(title="Bionic Turtle — FRM Quantitative & Risk Deep Dives", url="https://www.youtube.com/@bionicturtle", kind="youtube"),
            ResourceLink(title="AnalystPrep — FRM Part I & II Exam Prep", url="https://www.youtube.com/@AnalystPrep", kind="youtube"),
            ResourceLink(title="GARP Official YouTube Channel", url="https://www.youtube.com/@GARPvideo", kind="youtube"),
            ResourceLink(
                title=f"YouTube Topic Search: FRM {unit.title}",
                url=f"https://www.youtube.com/results?search_query=FRM+{unit.title.replace(' ', '+')}",
                kind="youtube",
            ),
        ]
        if any(k in unit.title.lower() for k in ("probability", "regression", "machine-learning", "statistics")):
            youtube_links.append(ResourceLink(title="StatQuest — Statistics & Machine Learning", url="https://www.youtube.com/@statquest", kind="youtube"))
            youtube_links.append(ResourceLink(title="Khan Academy — Probability & Statistics", url="https://www.youtube.com/@khanacademy", kind="youtube"))
        return study_links, youtube_links

    study_links = [
        ResourceLink(title="GARP RAI Official Curriculum & Chapters", url="https://www.garp.org/rai/program-exam", kind="official"),
        ResourceLink(title="GARP RAI Study Materials & Candidate Guide", url="https://www.garp.org/rai/study-materials", kind="official"),
        ResourceLink(title="2027 GARP RAI Candidate Guide", url="https://www.garp.org/landing/rai-candidate-guide", kind="official"),
    ]
    youtube_links = [
        ResourceLink(title="GARP Official YouTube Channel", url="https://www.youtube.com/@GARPvideo", kind="youtube"),
    ]

    haystack = f"{unit.module_id} {unit.title}".lower()
    if any(k in haystack for k in ("genai", "llm", "agentic", "natural language")):
        youtube_links.extend([
            ResourceLink(title="Andrej Karpathy — Intro to LLMs & Deep Learning", url="https://www.youtube.com/@AndrejKarpathy", kind="youtube"),
            ResourceLink(title="3Blue1Brown — Transformers & Attention Visualized", url="https://www.youtube.com/@3blue1brown", kind="youtube"),
            ResourceLink(title=f"YouTube Deep-Dive: {unit.title}", url=f"https://www.youtube.com/results?search_query={unit.title.replace(' ', '+')}+explained", kind="youtube"),
        ])
    elif any(k in haystack for k in ("tools", "unsupervised", "supervised", "semi-supervised", "reinforcement", "estimation", "performance", "history")):
        youtube_links.extend([
            ResourceLink(title="StatQuest with Josh Starmer — ML & Statistics", url="https://www.youtube.com/@statquest", kind="youtube"),
            ResourceLink(title="3Blue1Brown — Neural Networks & Gradient Descent", url="https://www.youtube.com/@3blue1brown", kind="youtube"),
            ResourceLink(title=f"YouTube Walkthrough: {unit.title}", url=f"https://www.youtube.com/results?search_query=StatQuest+{unit.title.replace(' ', '+')}", kind="youtube"),
        ])
    else:
        youtube_links.extend([
            ResourceLink(title=f"GARP RAI Topic Search: {unit.title}", url=f"https://www.youtube.com/results?search_query=GARP+RAI+{unit.title.replace(' ', '+')}", kind="youtube"),
            ResourceLink(title="StatQuest — Bias, Fairness & Model Evaluation", url="https://www.youtube.com/@statquest", kind="youtube"),
        ])

    if any(k in haystack for k in ("risk", "responsible", "ethical", "governance", "fairness", "explainability", "agentic")):
        study_links.extend([
            ResourceLink(title="NIST AI Risk Management Framework (AI RMF 1.0)", url="https://www.nist.gov/itl/ai-risk-management-framework", kind="framework"),
            ResourceLink(title="EU Artificial Intelligence Act Explorer", url="https://artificialintelligenceact.eu/", kind="framework"),
            ResourceLink(title="OECD AI Principles", url="https://oecd.ai/en/ai-principles", kind="framework"),
        ])

    return study_links, youtube_links


class StudyMaterialAI:
    """Produces structured daily study bundles via configured LLM or offline RAI engine."""

    def __init__(self, config: AgentConfig, ingestor: LocalMaterialsIngestor) -> None:
        self.config = config
        self.ingestor = ingestor

    def generate_bundle(self, unit: StudyUnit, entry: DailyPlanEntry | None = None) -> StudyBundle:
        """Synthesize a study brief, objectives, local PDF excerpts, MCQs, and flashcards."""
        chunks = self.ingestor.retrieve_for_unit(unit, limit=3)
        excerpts = [f"[{c.source_file} p.{c.page_number or 1}] {c.text[:360]}..." for c in chunks]
        extracted_los = []
        for c in chunks:
            extracted_los.extend(c.learning_objectives_found)
        combined_los = list(dict.fromkeys([*unit.learning_objectives, *extracted_los]))[:5]

        # Try configured LLM provider first if API key exists; gracefully fall back to offline engine.
        llm_bundle = self._try_llm_synthesis(unit, entry, excerpts, combined_los)
        if llm_bundle is not None:
            return llm_bundle

        return self._offline_synthesis(unit, entry, excerpts, combined_los)

    def _offline_synthesis(
        self,
        unit: StudyUnit,
        entry: DailyPlanEntry | None,
        excerpts: list[str],
        learning_objectives: list[str],
    ) -> StudyBundle:
        curated = _match_curated_entry(unit)
        q_text, opts, correct_idx, expl = curated["mcq"]
        phase_note = f" ({entry.phase} - {entry.focus_prompt})" if entry else ""
        if self.config.program == "frm-part1":
            exam_label, exam_q = "GARP FRM Part I", "100-question"
        elif self.config.program == "frm-part2":
            exam_label, exam_q = "GARP FRM Part II", "80-question"
        else:
            exam_label, exam_q = "GARP RAI", "80-question"

        exec_summary = (
            f"{unit.summary}{phase_note} "
            f"For the {exam_q} {exam_label} exam, connect technical mechanics of '{unit.title}' "
            f"directly to risk measurement, governance controls, and real-world financial practice."
        )

        concepts_str = ", ".join(unit.key_concepts) if unit.key_concepts else unit.title
        q2 = QuizQuestion(
            question=f"Within {exam_label} '{unit.module_title}', which focus area is central to '{unit.title}'?",
            options=[
                f"Applying {concepts_str} while evaluating associated risk drivers, assumptions, and controls",
                "Replacing all model documentation with unmonitored black-box predictions",
                "Eliminating out-of-sample testing once training loss converges",
                "Ignoring regulatory requirements when managing institutional risk",
            ],
            correct_index=0,
            explanation=f"{exam_label} emphasizes pairing quantitative/technical rigor ({concepts_str}) with disciplined risk identification and governance.",
            unit_id=unit.unit_id,
        )

        q1 = QuizQuestion(
            question=q_text,
            options=opts,
            correct_index=correct_idx,
            explanation=expl,
            unit_id=unit.unit_id,
        )

        flashcards = [
            Flashcard(
                front=f"What is the core objective of '{unit.title}' in {exam_label}?",
                back=unit.summary,
                unit_id=unit.unit_id,
            ),
            Flashcard(
                front=f"Name the primary risk/governance failure mode in '{unit.title}'.",
                back=curated["risk"],
                unit_id=unit.unit_id,
            ),
            Flashcard(
                front=f"Key concepts to recall for '{unit.title}':",
                back=concepts_str,
                unit_id=unit.unit_id,
            ),
        ]

        study_links, youtube_links = _curated_resources_for_unit(unit)
        return StudyBundle(
            unit_id=unit.unit_id,
            topic_title=entry.topic_title if entry else unit.title,
            module_title=unit.module_title,
            generated_by="curated-rai-engine",
            executive_summary=exec_summary,
            learning_objectives=learning_objectives,
            key_concepts=unit.key_concepts,
            risk_implications=curated["risk"],
            material_excerpts=excerpts,
            study_links=study_links,
            youtube_links=youtube_links,
            quiz_questions=[q1, q2],
            flashcards=flashcards,
        )

    def _try_llm_synthesis(
        self,
        unit: StudyUnit,
        entry: DailyPlanEntry | None,
        excerpts: list[str],
        learning_objectives: list[str],
    ) -> StudyBundle | None:
        prompt = self._build_prompt(unit, entry, excerpts, learning_objectives)

        gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        if gemini_key:
            try:
                from google import genai  # type: ignore

                client = genai.Client(api_key=gemini_key)
                resp = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                )
                parsed = self._parse_llm_json(resp.text or "")
                if parsed:
                    return self._bundle_from_json(parsed, unit, entry, excerpts, "gemini-2.5-flash")
            except Exception:
                pass

        openai_key = os.getenv("OPENAI_API_KEY", "").strip()
        if openai_key:
            try:
                r = requests.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"},
                    json={
                        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                        "messages": [{"role": "user", "content": prompt}],
                        "response_format": {"type": "json_object"},
                    },
                    timeout=30,
                )
                if r.ok:
                    content = r.json()["choices"][0]["message"]["content"]
                    parsed = self._parse_llm_json(content)
                    if parsed:
                        return self._bundle_from_json(parsed, unit, entry, excerpts, "openai")
            except Exception:
                pass

        anthropic_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        if anthropic_key:
            try:
                import anthropic  # type: ignore

                client = anthropic.Anthropic(api_key=anthropic_key)
                msg = client.messages.create(
                    model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
                    max_tokens=1200,
                    messages=[{"role": "user", "content": prompt}],
                )
                text_blocks = [b.text for b in msg.content if hasattr(b, "text")]
                parsed = self._parse_llm_json("\n".join(text_blocks))
                if parsed:
                    return self._bundle_from_json(parsed, unit, entry, excerpts, "anthropic")
            except Exception:
                pass

        return None

    @staticmethod
    def _build_prompt(
        unit: StudyUnit,
        entry: DailyPlanEntry | None,
        excerpts: list[str],
        learning_objectives: list[str],
    ) -> str:
        excerpts_block = "\n".join(excerpts) if excerpts else "(No local PDF excerpts ingested yet.)"
        focus = entry.focus_prompt if entry else unit.summary
        return (
            "You are an expert GARP Risk and AI (RAI) Certificate tutor. Return ONLY valid JSON with keys: "
            "executive_summary (str), learning_objectives (list[str]), key_concepts (list[str]), "
            "risk_implications (str), quiz_questions (list of {question, options[4], correct_index, explanation}), "
            "flashcards (list of {front, back}).\n\n"
            f"Module: {unit.module_title}\n"
            f"Topic: {unit.title}\n"
            f"Today's Focus: {focus}\n"
            f"Baseline Summary: {unit.summary}\n"
            f"Baseline LOs: {learning_objectives}\n"
            f"Local Study Excerpts:\n{excerpts_block}\n"
        )

    @staticmethod
    def _parse_llm_json(raw: str) -> dict[str, Any] | None:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()
        try:
            data = json.loads(cleaned)
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            return None

    @staticmethod
    def _bundle_from_json(
        data: dict[str, Any],
        unit: StudyUnit,
        entry: DailyPlanEntry | None,
        excerpts: list[str],
        provider: str,
    ) -> StudyBundle:
        questions = [
            QuizQuestion(
                question=q["question"],
                options=list(q["options"])[:4],
                correct_index=int(q["correct_index"]),
                explanation=q.get("explanation", ""),
                unit_id=unit.unit_id,
            )
            for q in data.get("quiz_questions", [])[:3]
        ]
        flashcards = [
            Flashcard(front=f["front"], back=f["back"], unit_id=unit.unit_id)
            for f in data.get("flashcards", [])[:4]
        ]
        study_links, youtube_links = _curated_resources_for_unit(unit)
        return StudyBundle(
            unit_id=unit.unit_id,
            topic_title=entry.topic_title if entry else unit.title,
            module_title=unit.module_title,
            generated_by=provider,
            executive_summary=data.get("executive_summary", unit.summary),
            learning_objectives=list(data.get("learning_objectives", unit.learning_objectives)),
            key_concepts=list(data.get("key_concepts", unit.key_concepts)),
            risk_implications=data.get("risk_implications", ""),
            material_excerpts=excerpts,
            study_links=study_links,
            youtube_links=youtube_links,
            quiz_questions=questions,
            flashcards=flashcards,
        )

    def answer_question(
        self,
        question: str,
        unit: StudyUnit,
        entry: DailyPlanEntry | None = None,
        api_key_override: str | None = None,
    ) -> dict[str, str]:
        """Answer a learner's question grounded in the GARP RAI unit and ingested materials."""
        chunks = self.ingestor.retrieve_for_unit(unit, limit=3)
        excerpts = [f"[{c.source_file} p.{c.page_number or 1}] {c.text[:400]}" for c in chunks]
        curated = _match_curated_entry(unit)

        prompt = (
            "You are an expert GARP Risk and AI (RAI) Certificate tutor. Answer concisely, clearly, and "
            "connect technical AI concepts to model risk, fairness, explainability, and governance.\n\n"
            f"Current Module: {unit.module_title}\n"
            f"Current Topic: {entry.topic_title if entry else unit.title}\n"
            f"Summary: {unit.summary}\n"
            f"Key Concepts: {', '.join(unit.key_concepts)}\n"
            f"Risk Lens: {curated['risk']}\n"
            f"Ingested Excerpts: {' | '.join(excerpts) if excerpts else 'None'}\n\n"
            f"Student Question: {question}"
        )

        gemini_key = (api_key_override or os.getenv("GEMINI_API_KEY", "")).strip()
        if gemini_key:
            try:
                from google import genai  # type: ignore

                client = genai.Client(api_key=gemini_key)
                resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
                if resp.text:
                    return {"answer": resp.text.strip(), "provider": "gemini-2.5-flash"}
            except Exception:
                pass

        openai_key = os.getenv("OPENAI_API_KEY", "").strip()
        if openai_key:
            try:
                r = requests.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"},
                    json={
                        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                        "messages": [{"role": "user", "content": prompt}],
                    },
                    timeout=30,
                )
                if r.ok:
                    ans = r.json()["choices"][0]["message"]["content"].strip()
                    return {"answer": ans, "provider": "openai"}
            except Exception:
                pass

        # Grounded offline tutor response
        excerpts_note = (
            "\n\n**From your uploaded materials:**\n" + "\n".join(f"- {ex}" for ex in excerpts[:2])
            if excerpts
            else ""
        )
        offline_answer = (
            f"**Topic Context ({unit.title} — {unit.module_title}):**\n"
            f"{unit.summary}\n\n"
            f"**Key Concepts:** {', '.join(unit.key_concepts)}\n\n"
            f"**Risk & Governance Takeaway:** {curated['risk']}"
            f"{excerpts_note}\n\n"
            f"*(Tip: Add a `GEMINI_API_KEY` in Settings or `.env` for open-ended conversational LLM tutoring.)*"
        )
        return {"answer": offline_answer, "provider": "curated-rai-tutor"}
