# LinkedIn Posts — BioPrep Validator

Two draft variations in English. Both are written as a 2nd-year Bioengineering student at Dalian University of Technology (DUT). Replace `https://github.com/graenvao/bioprep-validator` and `https://sulrr6ewwsnhffusbpqvr8.streamlit.app/` with the live links before posting, and add a screenshot or short screen recording of the app if you have one.

---

## Variation 1 — Technical / Engineering

**Hook: I built a tool that catches wet-lab mistakes before they reach the bench.**

Most failed molecular biology experiments don't fail at the PCR machine or the gel — they fail at the preparation step.

A wrong dilution. A buffer made from memory. A chemical combination no one checked.

So I built **BioPrep Validator** — a Wet-Lab Calculator & Chemical Safety Protocol Checker in Python + Streamlit.

What it does:

🧪 **Molarity & Dilution Calculator** — C₁V₁ = C₂V₂ with automatic unit conversion (M, mM, µM, nM, mg/mL, µg/mL, %). Solid-reagent mass is calculated with the molecular weight pulled automatically from the database.

🧫 **Buffer & Media Recipe Builder** — volume-scaled recipes for 1× PBS, 1 M Tris-HCl pH 8.0, 0.5 M EDTA pH 8.0, 1× TAE, and LB Broth.

⚠️ **Automated Safety Validator** — paste a draft protocol, select your reagents, and get Red / Yellow / Green alerts. The checker is backed by a curated database of 35 common reagents (formulas and molecular weights verified against PubChem) and 30 safety rules — 18 chemical-incompatibility rules and 12 critical mixing-order rules. It flags combinations like bleach + acid, sodium azide + acid, and errors like adding water to concentrated acid, and exports a downloadable protocol report (.md).

Engineering notes:
- Data-driven design: `data/reagents_db.csv` + `data/safety_rules.json`, no hard-coded chemistry in the UI
- Clean separation: `src/calculator.py` for calculations, `src/validator.py` for safety logic, `app.py` for the Streamlit interface
- Tested with pytest: unit conversion, dilution, mass calculation, and recipe scaling

Try it here:
🔗 Live demo: https://sulrr6ewwsnhffusbpqvr8.streamlit.app/
💻 Code: https://github.com/graenvao/bioprep-validator

What would you add next — SDS links, more recipes, or a saved-protocol history? I'd love feedback from lab researchers and engineers.

#Bioengineering #Biotechnology #WetLab #MolecularBiology #Microbiology #LabSafety #ChemicalSafety #Python #Streamlit #DataScience #STEM #DalianUniversityOfTechnology #DUT #StudentProject #Portfolio #OpenSource

---

## Variation 2 — Storytelling / Student

**I used to be scared of making buffers wrong. So I built something to help.**

Second year of Bioengineering at Dalian University of Technology, and I kept running into the same quiet fear in the lab:

Did I calculate that dilution right?
Is this the right amount of Tris for 500 mL?
Wait — can these two chemicals even be mixed?

No one wants to be the student who ruins a gel, wastes a week of samples, or — worse — creates a safety problem because a step was in the wrong order.

So for my portfolio project, I built **BioPrep Validator**.

It's a small Streamlit app that does three things I wish I'd had in my first year:

1. It does the molarity and dilution math for me, with the units handled properly.
2. It builds standard buffer and media recipes — PBS, Tris-HCl, EDTA, TAE, LB broth — scaled to exactly the volume I need.
3. It reads my draft protocol and warns me, in plain red / yellow / green, if a reagent combination or a mixing step looks dangerous.

Under the hood, I verified 35 reagents against PubChem and wrote 30 safety rules based on OSHA and standard biochemistry lab guidance. I also wrote pytest unit tests, because a calculator you can't trust is worse than no calculator at all.

It started as a way to stop second-guessing myself. I hope it helps other students feel a little more confident at the bench, too.

You can try the live demo and see the code here:
🔗 Live demo: https://sulrr6ewwsnhffusbpqvr8.streamlit.app/
💻 GitHub: https://github.com/graenvao/bioprep-validator

If you're a senior student, researcher, or lab manager — what do you wish someone had taught you about lab prep in year one?

#Bioengineering #StudentLife #WetLab #LabSafety #MolecularBiology #STEMStudents #LearnInPublic #Python #Streamlit #BuildInPublic #DalianUniversityOfTechnology #DUT #China #StudyAbroad #PortfolioProject

---

## Posting checklist

- [x] GitHub URL filled in: `https://github.com/graenvao/bioprep-validator`
- [x] Streamlit Cloud URL filled in: `https://sulrr6ewwsnhffusbpqvr8.streamlit.app/`
- [ ] Attach 1–2 screenshots: Tab 1 (Calculator), Tab 3 (red/yellow/green validator)
- [ ] Post Variation 1 for a technical audience, Variation 2 for a student / storytelling audience — do not post both on the same day
- [ ] Reply to comments with the repo link, not just in the post body
