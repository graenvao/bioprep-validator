**🌐 Language:** **English** | [中文](./README.zh-CN.md) | [Bahasa Indonesia](./README.id.md)

---

# BioPrep Validator

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.50%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Bioengineering](https://img.shields.io/badge/Bioengineering-Wet--Lab-2E7D32)](https://en.wikipedia.org/wiki/Bioengineering)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit%20Cloud-FF4B4B?logo=streamlit&logoColor=white)](https://sulrr6ewwsnhffusbpqvr8.streamlit.app/)

**Wet-Lab Calculator & Chemical Safety Protocol Checker**

BioPrep Validator helps molecular biology and microbiology students prepare reagents correctly — and catch dangerous mistakes *before* they reach the bench.

> Built as a portfolio project by a 2nd-year Bioengineering student at Dalian University of Technology (DUT).

## Live Demo

**Try it here — no installation needed:** [https://sulrr6ewwsnhffusbpqvr8.streamlit.app/](https://sulrr6ewwsnhffusbpqvr8.streamlit.app/)

Deployed on Streamlit Community Cloud from this repository (`graenvao/bioprep-validator`, branch `main`, main file `app.py`).

---

## The Problem

Wet-lab work looks simple on paper, but small preparation errors compound quickly:

- **Molarity and dilution math is error-prone.** Converting between M, mM, µM, nM, mg/mL, µg/mL, and % (w/v) by hand — especially under time pressure — leads to wrong stock concentrations and failed experiments.
- **Buffer and media recipes are inconsistent.** 1× PBS, Tris-HCl, EDTA, TAE, and LB broth are made from memory, screenshots, or scattered lab notes, with no scaling for the target volume.
- **Chemical incompatibilities are easy to miss.** Bleach + acid, sodium azide + acid or heavy metals, acrylamide monomer, ethidium bromide, phenol/chloroform — the hazards are real, but they are rarely checked systematically before a protocol starts.
- **Mixing order matters.** Adding water to concentrated acid, adding enzymes before the buffer is ready, or adding TEMED/APS at the wrong time can ruin a gel or create a safety incident.

BioPrep Validator brings the calculation, the recipe, and the safety check into one place, so preparation is reproducible and reviewable.

## Workbench upgrade

- Distinct calculation, recipe, protocol review and reference workspaces, with a
  benign sodium chloride classroom example.
- Calculation and recipe records remain visible after unrelated interactions.
  If an input changes the stale result and export are withheld until recalculated.
- Exact normalization basis is displayed: absolute molar units use mol/L,
  while mass-only dilution comparisons use g/L without requiring a fictitious
  molecular weight.
- JSON calculation and recipe records and reviewed-draft Markdown identify the
  exact local reference files with SHA-256 fingerprints.
- Reference table, recognized reagent references, and explicit no-match /
  not-assessed states support human review. No status is a safety approval.

## Features

### 1. Molarity & Dilution Calculator

- Dilution calculator using `C₁V₁ = C₂V₂`, with automatic unit conversion across M, mM, µM, nM, mg/mL, µg/mL, and % (w/v).
- Solid-reagent mass calculator: enter molarity and volume, and the molecular weight is pulled automatically from the reagent database.
- Reagent info card for the selected reagent: formula, molecular weight, storage temperature, GHS hazard codes, and practical safety notes.

### 2. Standard Buffer & Media Recipe Builder

Automatic, volume-scaled recipes for five lab standards:

- 1× PBS
- 1 M Tris-HCl, pH 8.0
- 0.5 M EDTA, pH 8.0
- 1× TAE
- LB Broth

Enter a target volume and get a scaled ingredient list, preparation steps, and a downloadable recipe.

### 3. Protocol Safety & Step Validator

- **Protocol Safety & Step Validator:** select your reagents and paste a draft protocol. The validator matches reagent combinations and step order against a curated safety-rules database.
- **Review statuses:** HIGH and MEDIUM alerts require review; ADVISORY, NO RULE MATCHES and NOT ASSESSED are distinct states. No status establishes safety.
- **Downloadable protocol report:** export the validation result as a `.md` report for your lab notebook or supervisor review.

## Data

The app is data-driven — calculations and checks read from local files, not hard-coded values:

| File | Contents |
|---|---|
| `data/reagents_db.csv` | **35 common reagents** for molecular biology and microbiology, with formula, molecular weight, category, water solubility, storage temperature, GHS hazard codes, and safety notes. Molecular weights and formulas verified against PubChem. |
| `data/safety_rules.json` | **35 safety rules** — 24 chemical-incompatibility rules and 11 critical mixing-order rules. Each rule has `rule_id`, `trigger_reagents`, `severity` (`HIGH` / `MEDIUM` / `LOW`), `warning_message`, and `mitigation_advice`. |

Examples covered include sodium azide + acid / heavy metals, bleach + acid (chlorine gas) and bleach + ammonia, acrylamide monomer neurotoxicity, ethidium bromide mutagenicity, acid-to-water mixing, and adding enzymes last after the buffer is prepared.

## System Architecture

```mermaid
flowchart TD
    User([User<br/>Student / Researcher]) --> App[app.py<br/>Streamlit UI<br/>4 tabs]

    App --> Calc[src/calculator.py<br/>Dilution C1V1=C2V2<br/>Mass from molarity<br/>Buffer recipes]
    App --> Val[src/validator.py<br/>Incompatibility check<br/>Mixing-order check<br/>Markdown report]

    Calc --> CSV[(data/reagents_db.csv<br/>35 reagents<br/>PubChem-verified MW)]
    Val --> JSON[(data/safety_rules.json<br/>35 rules<br/>24 incompatibility + 11 mixing-order)]

    Calc --> Out1[Calculated mass / volume<br/>Scaled recipe table]
    Val --> Out2[Rule-matched alerts<br/>Protocol report .md]

    Tests[tests/test_calculator.py<br/>pytest] --> Calc
```

**Flow in one sentence:** the Streamlit UI collects the user's inputs, `calculator.py` performs the unit-aware calculations and recipe scaling, `validator.py` checks the selected reagents and protocol text against the safety rules, and the results are shown as numbers, tables, and colour-coded alerts.

## Project Structure

```text
bioprep-validator/
├── app.py                      # Streamlit app — 4 tabs
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── LINKEDIN_POST.md            # LinkedIn drafts for this project
├── data/
│   ├── reagents_db.csv         # 35 reagents, PubChem-verified
│   └── safety_rules.json       # 35 safety rules
├── src/
│   ├── __init__.py
│   ├── calculator.py           # Dilution, mass, unit conversion, recipes
│   └── validator.py            # Incompatibility + mixing-order validation
└── tests/
    └── test_calculator.py      # pytest unit tests for calculator.py
```

## Installation & Running Locally

### Prerequisites

- Python 3.10+
- `pip`

### 1. Clone the repository

```bash
git clone https://github.com/graenvao/bioprep-validator.git
cd bioprep-validator
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the app

```bash
streamlit run app.py
```

Streamlit will print a local URL (usually `http://localhost:8501`). Open it in your browser — the app is mobile-friendly.

### 4. Run the tests

```bash
pytest
```

For verbose output:

```bash
pytest tests/test_calculator.py -v
```

The test suite covers unit conversion, dilution (`C₁V₁ = C₂V₂`), mass calculation with automatic molecular-weight lookup, buffer-recipe scaling, and input validation.

## How to Use

1. **Tab 1 — Molarity & Dilution Calculator:** pick a reagent, check its storage and GHS card, then calculate the mass to weigh out or the stock volume to pipette.
2. **Tab 2 — Buffer & Media Recipe Builder:** pick 1× PBS, 1 M Tris-HCl pH 8.0, 0.5 M EDTA pH 8.0, 1× TAE, or LB Broth, enter the target volume, and follow the scaled recipe.
3. **Tab 3 — Protocol Safety & Step Validator:** select the reagents you plan to use, paste your draft protocol steps, click validate, and review matched alerts and reference coverage. Download the `.md` report for supervisor review; no match is not approval.

## Tech Stack

- **Language:** Python 3.10+
- **Web UI:** Streamlit
- **Data:** CSV + JSON (local, version-controlled, no external API calls at runtime)
- **Testing:** pytest
- **Sources:** PubChem for reagent formulas and molecular weights; OSHA and standard biochemistry lab-safety guidance for the safety rules.

## Roadmap

- [ ] Add more reagents and cell-culture media recipes
- [ ] Add SDS links per reagent
- [ ] Add a saved-protocol history
- [ ] Add a printable PDF report option

## Lab Safety Disclaimer

**BioPrep Validator is an educational portfolio project. It is not a substitute for a Safety Data Sheet (SDS), your institution's Environmental Health & Safety (EHS) guidance, or your supervisor's instructions.**

- Always read the SDS for every chemical you use.
- Always wear the PPE required by your lab, work in a fume hood when required, and follow your institution's waste-disposal rules.
- Safety rules in this project are a curated starting point, not an exhaustive hazard assessment. If a rule and your lab's SOP disagree, follow your lab's SOP and ask your supervisor.
- The author is not liable for any injury, damage, or failed experiment resulting from the use of this tool.

## Author

**Muhammad Revo Akbar Alrasyid (Revo)** — 2nd-year Bioengineering student, Dalian University of Technology (DUT), Dalian, China.

GitHub: [github.com/graenvao](https://github.com/graenvao)

## License

MIT — see [`LICENSE`](LICENSE).
