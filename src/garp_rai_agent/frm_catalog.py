"""Official 2027 GARP FRM Part I and Part II curriculum catalog extracted from the 2027 FRM Guides."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from .models import CurriculumModule, CurriculumSnapshot, ExamLogistics, StudyUnit

FRM_SOURCE_URLS = [
    "https://www.garp.org/frm",
    "https://www.garp.org/frm/program-exams",
    "https://www.garp.org/frm/study-materials",
    "https://www.garp.org/frm/exam-logistics",
]

# (module_id, title, weight, description, [(chapter_title, summary, key_concepts, hours, learning_objectives)])
_FRM_PART1_SPEC: list[tuple[str, str, float, str, list[tuple[str, str, list[str], float, list[str]]]]] = [
    (
        "frm1-foundations-of-risk-management",
        "Foundations of Risk Management (20%)",
        0.20,
        "Foundational concepts of risk management, corporate governance, CAPM/APT, ERM, financial disasters, and the GARP Code of Conduct.",
        [
            ("Ch 1. The Building Blocks of Risk Management [FRM-1]", "Risk vs. risk-taking, expected vs. unexpected loss, risk classes, and risk aggregation.", ["Expected vs. Unexpected Loss", "Risk classes", "Risk aggregation"], 2.0, ["Explain the concept of risk and compare risk management with risk taking.", "Differentiate between expected loss and unexpected loss."]),
            ("Ch 2. How Do Firms Manage Financial Risk? [FRM-2]", "Risk appetite, risk-transfer strategies, and hedging advantages and challenges.", ["Risk appetite", "Hedging strategies", "Risk limits"], 2.0, ["Explain the relationship between risk appetite and a firm's risk management decisions.", "Evaluate advantages and disadvantages of hedging risk exposures."]),
            ("Ch 3. The Governance of Risk Management [FRM-3]", "Post-2008 governance reforms, board & audit committee roles, and incentives.", ["Board oversight", "Audit committee", "Risk appetite framework"], 2.0, ["Describe best practices for the governance of a firm's risk management processes.", "Evaluate the relationship between risk appetite, business strategy, and incentives."]),
            ("Ch 4. Credit Risk Transfer Mechanisms [FRM-4]", "Credit derivatives, securitization, SPVs, and lessons from subprime securitization.", ["Securitization & SPVs", "CDS", "Originate-to-distribute"], 2.0, ["Explain the process of securitization and describe an SPV.", "Evaluate the role of credit derivatives in the 2007-2009 financial crisis."]),
            ("Ch 5. Modern Portfolio Theory (MPT) and CAPM [FRM-5]", "Efficient frontier, CML, SML, beta, and Sharpe/Treynor/Jensen/Sortino/IR.", ["CAPM & Beta", "CML vs. SML", "Sharpe, Treynor, Jensen, Sortino"], 2.5, ["Apply CAPM to calculate expected return and interpret beta.", "Calculate and compare Sharpe, Treynor, Jensen's alpha, tracking error, information ratio, and Sortino ratio."]),
            ("Ch 6. Arbitrage Pricing Theory & Multifactor Models [FRM-6]", "APT assumptions vs. CAPM, factor betas, multi-factor hedging, Fama-French 3-factor.", ["APT", "Factor betas", "Fama-French 3-factor"], 2.0, ["Compare APT to CAPM and calculate expected return using multifactor models.", "Describe and apply the Fama-French three-factor model."]),
            ("Ch 7. Principles for Effective Data Aggregation & Risk Reporting [FRM-7]", "BCBS 239 governance, data architecture, IT infrastructure, and reporting quality.", ["BCBS 239", "Data lineage", "Risk reporting"], 1.5, ["Describe key governance principles related to risk data aggregation and risk reporting."]),
            ("Ch 8. Enterprise Risk Management and Future Trends [FRM-8]", "ERM vs. siloed risk, risk culture, scenario analysis, and capital planning.", ["ERM", "Risk culture", "Scenario analysis"], 2.0, ["Compare an ERM program with a traditional silo-based program.", "Explain the role of scenario analysis in stress testing and capital planning."]),
            ("Ch 9. Learning from Financial Disasters [FRM-9]", "Case studies: LTCM, Metallgesellschaft, Barings, Enron, Lehman, London Whale, SWIFT, VW.", ["LTCM & Model Risk", "Metallgesellschaft", "Barings & Rogue Trading"], 2.5, ["Analyze interest rate, liquidity, hedging, model, governance, and cyber failures across major disasters."]),
            ("Ch 10. Anatomy of the Great Financial Crisis of 2007-2009 [FRM-10]", "Subprime mortgages, CDOs, short-term wholesale funding, and central bank responses.", ["Subprime & CDOs", "Wholesale funding", "Systemic risk"], 2.0, ["Explain the role of subprime mortgages, CDOs, and short-term wholesale funding in 2007-2009."]),
            ("Ch 11. GARP Code of Conduct [FRM-11]", "Professional integrity, conflicts of interest, confidentiality, and violations.", ["Code of Conduct", "Conflicts of interest", "Confidentiality"], 1.5, ["Describe responsibilities for integrity, ethical conduct, conflicts of interest, and confidentiality."]),
        ],
    ),
    (
        "frm1-quantitative-analysis",
        "Quantitative Analysis (20%)",
        0.20,
        "Probability, distributions, hypothesis testing, OLS & multiple regression, time series, simulation, and machine learning.",
        [
            ("Ch 1–2. Probability & Random Variables [QA-1, QA-2]", "Bayes' rule, conditional probability, PMF/PDF/CDF, moments, and quantiles.", ["Bayes' rule", "PMF/PDF/CDF", "4 Population Moments"], 2.5, ["Explain and apply Bayes' rule.", "Explain linear transformations on mean, variance, skewness, and kurtosis."]),
            ("Ch 3–4. Univariate & Multivariate Distributions [QA-3, QA-4]", "Binomial, Poisson, Normal, Lognormal, t, F, Chi-square, covariance, correlation, iid.", ["Key distributions", "Covariance & correlation", "Mixture distributions"], 2.5, ["Illustrate properties of Bernoulli, Binomial, Poisson, Normal, Lognormal, t, Chi-squared, F, Exponential, Beta.", "Calculate variance of a weighted sum of random variables."]),
            ("Ch 5–6. Sample Moments & Hypothesis Testing [QA-5, QA-6]", "BLUE, LLN, CLT, Type I/II errors, p-values, confidence intervals, multiple testing.", ["LLN & CLT", "Type I vs. Type II error", "p-values & CIs"], 2.5, ["Explain BLUE, LLN, and CLT.", "Differentiate Type I and Type II errors, power, and p-values."]),
            ("Ch 7–9. Linear Regression & Diagnostics [QA-7, QA-8, QA-9]", "Single/multiple OLS, R2/adjusted-R2, F-tests, heteroskedasticity, multicollinearity, outliers.", ["OLS assumptions", "R2 vs. Adjusted R2", "Heteroskedasticity & VIF"], 3.0, ["Construct hypothesis tests for single and multiple regression coefficients.", "Test for heteroskedasticity, multicollinearity, and omitted variable bias."]),
            ("Ch 10–11. Stationary & Non-Stationary Time Series [QA-10, QA-11]", "Covariance stationarity, AR/MA/ARMA, ACF/PACF, Ljung-Box Q, unit roots, seasonality.", ["AR/MA/ARMA", "Box-Pierce / Ljung-Box", "Unit roots & random walks"], 3.0, ["Assess stationarity and calculate AR/MA/ARMA forecasts.", "Describe unit roots, seasonality modeling, and interval forecasts."]),
            ("Ch 12–13. Returns, Volatility, Correlation & Simulation [QA-12, QA-13]", "Log returns, Jarque-Bera, power law, Monte Carlo variance reduction, bootstrapping.", ["Jarque-Bera", "Antithetic & control variates", "Bootstrapping"], 2.5, ["Calculate Jarque-Bera and compare correlation vs. dependence.", "Explain Monte Carlo sampling error reduction and bootstrapping."]),
            ("Ch 14–15. Machine-Learning Methods & Prediction [QA-14, QA-15]", "Rescaling, train/val/test, PCA, k-means, NLP, RL Q-values, Ridge/LASSO, Trees, SVM, NN.", ["Ridge vs. LASSO", "PCA & k-means", "Confusion matrix & NN"], 3.0, ["Differentiate supervised, unsupervised, and reinforcement learning.", "Compare Ridge/LASSO, trees, ensembles, KNN, SVM, and neural networks."]),
        ],
    ),
    (
        "frm1-financial-markets-and-products",
        "Financial Markets and Products (30%)",
        0.30,
        "Financial institutions, derivatives mechanics, central clearing, hedging, FX, forwards/futures, options, interest rates, corporate bonds, MBS, and swaps.",
        [
            ("Ch 1–3. Banks, Insurance, Pensions & Funds [FMP-1, FMP-2, FMP-3]", "Economic vs. regulatory capital, moral hazard, loss/combined ratios, ETFs, hedge fund fees.", ["Banking vs. trading book", "Combined ratio", "High-water mark & hurdle"], 2.5, ["Compare economic vs. regulatory capital and moral hazard.", "Calculate hedge fund fees and property-casualty insurance ratios."]),
            ("Ch 4–6. Derivatives, Exchanges, OTC & Central Clearing [FMP-4, FMP-5, FMP-6]", "Linear vs. non-linear payoffs, margining, netting, SPVs, and CCP risk/loss waterfalls.", ["Hedgers/speculators/arbitrageurs", "Initial & variation margin", "CCP & netting"], 2.5, ["Calculate option and forward payoffs.", "Compare bilateral vs. centrally cleared OTC markets and CCP risks."]),
            ("Ch 7–8. Futures Markets & Hedging with Futures [FMP-7, FMP-8]", "Marking to market, basis risk, minimum-variance hedge ratio, tailing, beta adjustment, stack-and-roll.", ["Basis risk", "Optimal hedge ratio", "Tailing the hedge"], 3.0, ["Calculate optimal hedge ratio, tailing adjustment, and stack-and-roll risks."]),
            ("Ch 9. Foreign Exchange Markets [FMP-9]", "Spot/forward quotes, transaction/translation/economic risk, PPP, covered & uncovered IRP.", ["Bid-ask & forward quotes", "PPP & Interest Rate Parity", "FX hedging"], 2.5, ["Use interest rate parity and purchasing power parity to calculate forward FX rates."]),
            ("Ch 10–11. Pricing Financial & Commodity Forwards/Futures [FMP-10, FMP-11]", "Cost-of-carry, index arbitrage, storage costs, lease rate, convenience yield, contango/backwardation.", ["Cost of carry", "Convenience yield", "Contango vs. backwardation"], 2.5, ["Calculate forward prices with income/yield, storage costs, and convenience yield."]),
            ("Ch 12–15. Options Markets, Properties, Strategies & Exotics [FMP-12 to FMP-15]", "Moneyness, upper/lower bounds, put-call parity, spreads/PPNs, barrier/Asian/binary/lookback options.", ["Put-call parity", "Covered call & protective put", "Exotic options"], 3.0, ["Apply put-call parity and bounds.", "Calculate payoffs for spreads, combinations, PPNs, and exotic options."]),
            ("Ch 16–17. Properties of Interest Rates & Corporate Bonds [FMP-16, FMP-17]", "SOFR/Treasury/repo, spot/forward/par rates, bootstrapping, Macaulay/modified duration, convexity, credit spreads.", ["Bootstrapping & FRAs", "Duration & convexity", "Credit spread vs. default risk"], 3.0, ["Bootstrap zero rates, compute forward rates/FRAs, and apply duration + convexity."]),
            ("Ch 18–20. Mortgages/MBS, Interest Rate Futures & Swaps [FMP-18, FMP-19, FMP-20]", "SMM/CPR, IOs/POs/CMOs, OAS, CTD Treasury futures, duration hedge, plain-vanilla & currency swaps.", ["CPR/SMM & OAS", "Cheapest-to-deliver (CTD)", "IRS & currency swap valuation"], 3.0, ["Calculate SMM/CPR, CTD cost, duration-based hedge ratio, and IRS/currency swap value."]),
        ],
    ),
    (
        "frm1-valuation-and-risk-models",
        "Valuation and Risk Models (30%)",
        0.30,
        "VaR, Expected Shortfall, EWMA/GARCH, credit ratings, country risk, credit/operational risk, stress testing, fixed-income risk, binomial trees, BSM, and Greeks.",
        [
            ("Ch 1–2. Measures of Financial Risk & Applying VaR [VRM-1, VRM-2]", "VaR vs. ES, coherent risk measures, historical simulation, delta-normal, Monte Carlo.", ["VaR vs. Expected Shortfall", "Subadditivity / coherence", "Delta-normal vs. historical"], 3.0, ["Explain why VaR is not coherent and calculate ES.", "Calculate VaR via delta-normal, historical simulation, and Monte Carlo."]),
            ("Ch 3. Measuring and Monitoring Volatility [VRM-3]", "Fat tails, regime switching, EWMA, GARCH(1,1) mean reversion, implied volatility.", ["EWMA", "GARCH(1,1) persistence", "Mean reversion"], 2.5, ["Apply EWMA and GARCH(1,1) to estimate conditional and multi-horizon volatility."]),
            ("Ch 4–5. Credit Ratings & Country Risk [VRM-4, VRM-5]", "Hazard rates, recovery, TTC vs. PIT, transition matrices, sovereign defaults & CDS spreads.", ["Hazard rate & PD", "TTC vs. PIT ratings", "Transition matrices"], 2.5, ["Calculate unconditional default probability from hazard rate and interpret migration matrices."]),
            ("Ch 6–8. Credit Risk, Operational Risk & Stress Testing [VRM-6, VRM-7, VRM-8]", "EL/UL, Vasicek, CreditMetrics, Euler's theorem, Basel op-risk SMA/RCSA/KRI, reverse stress testing.", ["EL & UL", "Vasicek & CreditMetrics", "SMA, RCSA & reverse stress test"], 3.0, ["Calculate EL/UL and apply Vasicek/Euler.", "Compare BIA, SA, AMA, SMA and describe stress-testing governance."]),
            ("Ch 9–11. Bond Pricing Conventions, Rates & Returns [VRM-9, VRM-10, VRM-11]", "Law of one price, STRIPS, clean vs. dirty price, day-count, YTM, carry roll-down P&L decomposition.", ["Clean vs. dirty price", "Spot/forward/par curves", "Carry roll-down P&L"], 2.5, ["Construct replicating bond portfolios and decompose bond P&L into carry, roll-down, rate, and spread."]),
            ("Ch 12–13. DV01, Duration, Convexity & Key Rate 01 [VRM-12, VRM-13]", "DV01 hedging, effective duration/convexity, bullet vs. barbell, PCA term structure, KR01, forward bucket 01.", ["DV01 & effective duration", "Bullet vs. barbell", "KR01 & PCA shifts"], 3.0, ["Hedge portfolios using DV01, effective duration/convexity, and KR01."]),
            ("Ch 14–16. Binomial Trees, Black-Scholes-Merton & Greeks [VRM-14, VRM-15, VRM-16]", "1/2-step binomial trees, BSM assumptions & formula, delta/gamma/vega/theta/rho, dynamic hedging.", ["Binomial trees", "Black-Scholes-Merton", "Delta-gamma-vega hedging"], 3.0, ["Price options with binomial trees and BSM; maintain delta-neutral and gamma-neutral portfolios."]),
        ],
    ),
]

_FRM_PART2_SPEC: list[tuple[str, str, float, str, list[tuple[str, str, list[str], float, list[str]]]]] = [
    (
        "frm2-market-risk",
        "Market Risk Measurement and Management (20%)",
        0.20,
        "Parametric/non-parametric VaR & ES, EVT, backtesting & PIT, VaR mapping, correlation & copulas, term structure models, volatility smiles, and FRTB.",
        [
            ("MR-1 to MR-3. VaR/ES Estimation, Bootstrap & Extreme Value Theory", "Parametric, historical/age/vol/corr/filtered HS, QQ plots, GEV vs. POT/GPD.", ["Age/Vol-weighted HS", "GEV vs. POT (GPD)", "QQ plots"], 3.0, ["Compare age-, volatility-, correlation-, and filtered HS.", "Apply GEV and POT/Generalized Pareto Distribution."]),
            ("MR-4 to MR-7. Backtesting VaR, VaR Mapping & Validation (PIT)", "Kupiec/Christoffersen exceptions, Basel zones, fixed-income/derivative VaR mapping, PIT/KS/AD tests.", ["Basel backtesting zones", "VaR mapping", "PIT & KS/AD tests"], 3.0, ["Evaluate VaR models via exception counts, conditional coverage, and PIT tests.", "Map fixed-income and derivative portfolios to primitive risk factors."]),
            ("MR-8 to MR-10. Correlation Risk & Copulas", "Correlation swaps, quanto options, mean reversion, and Gaussian copula default-time modeling.", ["Correlation swaps", "Mean reversion", "Gaussian copula"], 2.5, ["Describe correlation swaps and derive joint default probability with the Gaussian copula."]),
            ("MR-11 to MR-16. Regression Hedging & Term Structure Models", "Regression/PCA hedging, risk-neutral trees, Ho-Lee, Vasicek, CIR, lognormal, and Gauss+ models.", ["Regression & PCA hedge", "Ho-Lee, Vasicek, CIR", "Gauss+ model"], 3.5, ["Calculate regression hedges and compare Ho-Lee, Vasicek, CIR, and Gauss+."]),
            ("MR-17 to MR-18. Volatility Smiles & FRTB", "Equity skew vs. FX smile, volatility surfaces, FRTB liquidity horizons, trading vs. banking book, PLA.", ["Vol smile & skew", "Vol surface", "FRTB & PLA test"], 2.5, ["Explain equity/FX volatility smiles and FRTB ES liquidity-horizon capital rules."]),
        ],
    ),
    (
        "frm2-credit-risk",
        "Credit Risk Measurement and Management (20%)",
        0.20,
        "Credit governance, IFRS 9, capital structure, retail scoring, sovereign risk, Merton/KMV/CreditRisk+/CreditMetrics, CVA/DVA/xVA, CCPs, wrong-way risk, and securitization.",
        [
            ("CR-1 to CR-4. Credit Fundamentals, Governance, IFRS 9 & Capital", "Three lines of defense, lending policies, IFRS 9 ECL, economic capital, binomial/portfolio UL.", ["IFRS 9 ECL", "Portfolio UL", "3 Lines of Defense"], 2.5, ["Explain IFRS 9 expected loss and calculate portfolio unexpected loss contribution."]),
            ("CR-5 to CR-8. Credit Scoring, Retail Risk & Country Risk", "CAMEL, Merton distance-to-default, CAP/Accuracy Ratio, retail risk-based pricing, Damodaran sovereign risk.", ["Merton DD", "CAP & Accuracy Ratio", "Sovereign spreads"], 3.0, ["Apply Merton model and interpret CAP/AR scorecard metrics."]),
            ("CR-9 to CR-13. Default Probabilities, Credit VaR & Credit Derivatives", "Hazard rates, CDS-bond basis, CreditMetrics/CreditRisk+/Vasicek IRB, single-factor model, synthetic CDOs.", ["CDS & hazard rates", "Basel IRB Vasicek", "Base vs. compound correlation"], 3.5, ["Estimate hazard rates from CDS spreads and calculate Credit VaR under single-factor/Vasicek."]),
            ("CR-14 to CR-18. Counterparty Credit Risk, ISDA, Netting, Margin & CCPs", "ISDA Master Agreement, trade compression, CSA thresholds/MTA/haircuts, rehypothecation, CCP novation & waterfall.", ["ISDA & CSA margin", "Trade compression", "CCP loss waterfall"], 3.0, ["Calculate CSA credit support amount, trade compression net notional, and CCP default waterfalls."]),
            ("CR-19 to CR-23. Exposure Profiles, CVA/BCVA, WWR & Securitization", "EE/PFE/EPE/EEPE, UCVA/DVA/BCVA, wrong-way risk, CCR stress tests, cash waterfalls, MPR/DSCR/WAC/WAM/WAL.", ["PFE / EPE / EEPE", "BCVA & Wrong-Way Risk", "Securitization waterfall"], 3.5, ["Calculate EE/PFE/EPE, BCVA, stressed CVA, and securitization waterfall cash flows."]),
        ],
    ),
    (
        "frm2-operational-risk-and-resilience",
        "Operational Risk and Resilience (20%)",
        0.20,
        "OpRisk frameworks, Basel taxonomy, RCSA/KRI/bowtie, cyber resilience, AML/CFT, third-party risk, model validation, CCAR/SCAP, RAROC, and Basel I–III/SMA.",
        [
            ("ORR-1 to ORR-7. OpRisk Framework, Taxonomy, Measurement & Reporting", "7 Basel II event types, operational resilience, RCSA, KRI/KPI/KCI, Swiss cheese & bowtie, fault trees.", ["7 Basel event types", "RCSA & KRI/KCI", "Bowtie & fault tree"], 3.0, ["Apply Basel Level 1-3 taxonomy, RCSA, KRIs, bowtie, and fault-tree estimation."]),
            ("ORR-8 to ORR-14. Cyber, AML/Fraud, Third-Party & Compliance", "BCBS cyber resilience, Equifax, ML/FT risk management, USAA, Fed outsourcing guidance, MiFID II/Dodd-Frank.", ["BCBS cyber resilience", "AML/FT controls", "Fed outsourcing risk"], 3.0, ["Evaluate cyber-resilience metrics, ML/FT customer due diligence, and third-party vendor controls."]),
            ("ORR-15 to ORR-19. Model Risk Validation, Stress Testing, RAROC & Economic Capital", "FDIC model risk guidance, Schuermann EBA/CCAR/SCAP, RAROC/adjusted RAROC, BIS economic capital.", ["Model validation (ORR-15/16)", "CCAR vs. SCAP", "RAROC & hurdle rate"], 3.0, ["Describe strong model validation controls, bank stress-testing challenges, and RAROC capital allocation."]),
            ("ORR-20 to ORR-24. Capital Planning & Basel I / II / 2.5 / III / SMA", "Fed Capital Plan Rule, Basel II 3 pillars & IRB, Basel 2.5 sVaR/IRC, Basel III CET1/buffers/LCR/NSFR/CoCos, Dec 2017 output floor & SMA.", ["Basel III CET1/LCR/NSFR", "Output floor (72.5%)", "SMA (BIC x ILM)"], 3.5, ["Calculate Tier 1/buffers/LCR/NSFR, explain Basel III 2017 output floor, and compute SMA op-risk capital."]),
        ],
    ),
    (
        "frm2-liquidity-and-treasury",
        "Liquidity and Treasury Risk Measurement and Management (15%)",
        0.15,
        "LVaR, liquidity black holes, EWIs, intraday liquidity, dealer banks, stress testing, CFP, repos, liquidity transfer pricing, USD shortage, CIP basis, and ALM.",
        [
            ("LTR-1 to LTR-6. Liquidity Risk, LVaR, Leverage, EWIs & Intraday", "Cost of liquidation, LVaR, Northern Rock/Ashanti/MG, liquidity black holes, EWIs, intraday flows.", ["LVaR & liquidation cost", "Early Warning Indicators", "Intraday liquidity"], 2.5, ["Calculate LVaR, evaluate EWI guidelines, and describe intraday liquidity tracking."]),
            ("LTR-7 to LTR-11. Monitoring, Dealer Banks, Stress Testing & CFP", "Deterministic vs. stochastic cash flows, Duffie dealer bank mechanics, liquid asset buffer, CFP design.", ["Dealer bank runs", "Liquidity stress tests", "Contingency funding plan"], 2.5, ["Analyze dealer bank failure mechanics, stress-test design, and CFP governance."]),
            ("LTR-12 to LTR-17. Non-Deposit Funding, Repos, LTP, CIP & ALM", "Available funds gap, general vs. special repo, matched-maturity marginal LTP, USD shortage, CIP basis, duration gap.", ["Repo special spreads", "Matched-maturity LTP", "CIP basis & duration gap"], 3.0, ["Calculate repo settlement/special advantage, LTP cost, and interest/duration gap ALM."]),
        ],
    ),
    (
        "frm2-investment-management",
        "Risk Management and Investment Management (15%)",
        0.15,
        "Factor investing, Grinold's fundamental law, portfolio construction, component/marginal VaR, risk budgeting, performance attribution, hedge funds, private credit/markets, due diligence, MDS, and illiquid assets.",
        [
            ("IM-1 to IM-4. Factor Theory, Low-Risk Anomaly & Portfolio Construction", "SDFs, value/momentum, Grinold's IR = IC * sqrt(BR), alpha neutralization, optimal no-trade region.", ["Factor risk premiums", "Fundamental Law (IR)", "Alpha neutralization"], 3.0, ["Apply Grinold's fundamental law and evaluate portfolio construction techniques."]),
            ("IM-5 to IM-7. Portfolio VaR, Risk Budgeting & Performance Evaluation", "Incremental/marginal/component VaR, risk budgets, time- vs. dollar-weighted, M2, market timing, Brinson attribution.", ["Marginal & Component VaR", "Risk budgeting", "M2 & market timing"], 3.0, ["Calculate marginal/component VaR, risk budgets, M2, and performance attribution."]),
            ("IM-8 to IM-14. Hedge Funds, Private Credit, Private Markets & Due Diligence", "Merger/convertible arbitrage, IMF private credit, private market multiples, ODD/fraud red flags (Madoff), distress remedies.", ["Hedge fund strategies", "Private credit risks", "ODD & Madoff red flags"], 3.0, ["Evaluate private credit stability risks, private market performance, and manager due diligence."]),
            ("IM-15 to IM-17. Market-Driven Scenarios, Fund Liquidity & Illiquid Assets", "Mahalanobis distance MDS, t-cost model, redemption waterfall/gates, and unsmoothing illiquid returns.", ["Mahalanobis MDS", "Redemption waterfall", "Unsmoothing returns"], 2.5, ["Describe MDS scenario z-scores, fund redemption risk tools, and return unsmoothing."]),
        ],
    ),
    (
        "frm2-current-issues",
        "Current Issues in Financial Markets (10%, Online Only)",
        0.10,
        "AI in capital markets & financial stability, private credit & NBFIs, geopolitical risk, fiscal debt, tariffs, crypto/tokenization, digital resilience, and post-quantum cryptography.",
        [
            ("CI-1 to CI-2. Artificial Intelligence in Capital Markets & Financial Stability", "IMF (Oct 2024) & FSB (Nov 2024): GenAI uses, supply/demand drivers, third-party concentration, correlations, cyber, misalignment.", ["AI market dynamics", "FSB AI vulnerabilities", "Third-party concentration"], 2.5, ["Assess AI financial stability risks: vendor concentration, market correlations, cyber, model risk."]),
            ("CI-3 to CI-7. Private Credit, Bank-NBFI Linkages, Geopolitics & Fiscal/Trade Policy", "BIS private credit, BCBS bank-NBFI stress scenarios, IMF geopolitics, fiscal debt-at-risk, tariffs & fragmentation.", ["Bank-NBFI linkages", "Geopolitical tail pricing", "Debt-at-risk & tariffs"], 2.5, ["Analyze bank-NBFI transmission channels, geopolitical risk pricing, and debt/tariff shocks."]),
            ("CI-8 to CI-11. Crypto, Tokenization, Digital Resilience & Quantum-Readiness", "Bali Fintech Agenda, BCBS crypto treatment, IMF tokenization, cyber macroprudential tools, BIS PQC roadmap.", ["Tokenization frictions", "Digital resilience", "Post-quantum cryptography"], 2.5, ["Evaluate tokenization externalities, cyber macroprudential tools, and BIS quantum-readiness roadmap."]),
        ],
    ),
]


def build_frm_snapshot(part: str, tz_name: str = "Asia/Kolkata") -> CurriculumSnapshot:
    """Construct a CurriculumSnapshot for 'frm-part1' or 'frm-part2' from the 2027 FRM Guides."""
    is_part1 = part == "frm-part1"
    spec = _FRM_PART1_SPEC if is_part1 else _FRM_PART2_SPEC
    label = "GARP FRM® Part I (2027)" if is_part1 else "GARP FRM® Part II (2027)"
    q_count = 100 if is_part1 else 80

    modules: list[CurriculumModule] = []
    units: list[StudyUnit] = []
    unit_idx = 0

    for mod_order, (mod_id, title, weight, desc, chapters) in enumerate(spec, start=1):
        ch_titles = [c[0] for c in chapters]
        modules.append(
            CurriculumModule(
                module_id=mod_id,
                order_index=mod_order,
                title=title,
                description=desc,
                chapters=ch_titles,
                is_optional=False,
                exam_focus_weight=weight,
            )
        )
        for ch_title, summary, concepts, hours, los in chapters:
            unit_idx += 1
            units.append(
                StudyUnit(
                    unit_id=f"{'p1' if is_part1 else 'p2'}-u{unit_idx:02d}",
                    module_id=mod_id,
                    module_title=title,
                    order_index=unit_idx,
                    title=ch_title,
                    summary=summary,
                    key_concepts=concepts,
                    learning_objectives=los,
                    estimated_hours=hours,
                    is_optional=False,
                )
            )

    logistics = ExamLogistics(
        question_count=q_count,
        duration_hours=4.0,
        scoring_format="Pass/Fail with quartile breakdown (within 8 weeks of exam window); no penalty for wrong answers",
        windows=[
            {"summary": "May 2027: Part I May 8-13 | Part II May 15-17 | Early Reg Dec 1, 2026 - Jan 31, 2027 | Sched Deadline Apr 23"},
            {"summary": "August 2027: Part I Aug 13-14 (AM) | Part II Aug 13-14 (PM) | Early Reg Mar 1 - Apr 30 | Sched Deadline Jul 30"},
            {"summary": "November 2027: Part I Nov 13-18 | Part II Nov 20-22 | Early Reg May 1 - Jul 31 | Sched Deadline Oct 29"},
        ],
        study_resources=[
            {"title": "GARP FRM Program & Exams", "url": "https://www.garp.org/frm/program-exams"},
            {"title": "2027 FRM Study Materials & Practice Exams", "url": "https://www.garp.org/frm/study-materials"},
            {"title": "2027 FRM Candidate Guide", "url": "https://www.garp.org/landing/frm-candidate-guide"},
            {"title": "2027 FRM Exam Logistics & Dates", "url": "https://www.garp.org/frm/exam-logistics"},
        ],
        faqs=[
            {
                "question": "How much time do I need to prepare for the FRM Exam?",
                "answer": "Candidates report ~275 hours on average (ranging 100-400+ hours). At 30 min/day from Dec 2026, targeting August or November 2027 gives ample runway; May 2027 is achievable with weekend review blocks.",
            },
            {
                "question": "Which calculators are approved for the FRM Exam?",
                "answer": "HP 12C (incl. Platinum/25th/30th/Prestige), HP 10B II / 10B II+, HP 20B, and TI BA II Plus (incl. Professional).",
            },
        ],
    )

    return CurriculumSnapshot(
        source_urls=FRM_SOURCE_URLS,
        extracted_at=datetime.now(ZoneInfo(tz_name)).isoformat(),
        program_name=label,
        modules=modules,
        units=units,
        exam_logistics=logistics,
    )
