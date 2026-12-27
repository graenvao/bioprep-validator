"""BioPrep: deterministic wet-lab calculation and review workbench."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

import streamlit as st

from src.calculator import (
    calculate_dilution, calculate_mass_for_reagent, get_buffer_recipe,
    list_buffer_names, load_reagents,
)
from src.validator import generate_markdown_report, load_safety_rules, validate_protocol

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REVIEW = (
    "Educational calculation and screening only. Verify the reagent's bottle/SDS, "
    "institutional SOP and supervisor review. No alert status establishes safety."
)
MOLAR_UNITS = ["M", "mM", "uM", "nM"]
MASS_UNITS = ["mg/mL", "ug/mL", "% (w/v)"]
VOLUME_UNITS = ["mL", "L", "uL"]

st.set_page_config(page_title="BioPrep Validator", page_icon="B", layout="wide")


@st.cache_data
def _load_reference():
    paths = [DATA_DIR / "reagents_db.csv", DATA_DIR / "safety_rules.json"]
    return (
        load_reagents(paths[0]), load_safety_rules(paths[1]),
        {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
    )


def _fmt(value: float) -> str:
    return "0" if value == 0 else f"{value:.5g}"


def _reagent_markdown(recipe: dict, provenance: dict) -> str:
    lines = [f"# {recipe['buffer_name']} — {recipe['target_volume_ml']:g} mL",
             "", REVIEW, "", "| Component | Amount | Unit | Notes |", "|---|---|---|---|"]
    for c in recipe["components"]:
        lines.append(f"| {c['name']} | {c['amount']} | {c['unit']} | {c['notes']} |")
    lines.extend(["", "## Steps", ""])
    lines.extend(f"{i}. {step}" for i, step in enumerate(recipe["steps"], 1))
    lines.extend(["", "## Reference file SHA-256", ""])
    lines.extend(f"- {name}: {digest}" for name, digest in provenance.items())
    return "\n".join(lines) + "\n"


def _reagent_csv(recipe: dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["component", "amount", "unit", "notes"])
    for c in recipe["components"]:
        writer.writerow([c["name"], c["amount"], c["unit"], c["notes"]])
    return buf.getvalue()


def _download_record(kind: str, inputs: dict, result: dict, provenance: dict):
    record = {"schema": "bioprep-record-v1", "kind": kind, "inputs": inputs,
              "result": result, "reference_sha256": provenance, "disclaimer": REVIEW}
    st.download_button("Download calculation record (.json)",
                       json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False),
                       file_name=f"bioprep_{kind}.json", mime="application/json",
                       key=f"download_{kind}")


def _record(key: str, inputs: dict, submitted: bool, calculate):
    """Show only results tied to the inputs currently visible in the form."""
    if submitted:
        try:
            st.session_state[key] = (inputs.copy(), calculate(), None)
        except (ValueError, OverflowError) as exc:
            st.session_state[key] = (inputs.copy(), None, str(exc))
    previous = st.session_state.get(key)
    if previous is None:
        st.caption("Run the calculation to verify these inputs.")
        return None
    saved, result, error = previous
    if saved != inputs:
        st.info("Inputs changed. Recalculate before exporting or using a result.")
        return None
    if error:
        st.error(error)
    return result


def _demo():
    st.session_state.update({
        "reagent": "NaCl", "mass_molarity": 100.0, "mass_molarity_unit": "mM",
        "mass_volume": 100.0, "mass_volume_unit": "mL",
        "c1": 1.0, "c1_unit": "M", "c2": 100.0, "c2_unit": "mM",
        "v2": 100.0, "v2_unit": "mL",
    })


def _protocol_demo():
    st.session_state["chosen"] = ["NaCl"]
    st.session_state["protocol_text"] = "Classroom worksheet example. Review sodium chloride SDS and record the approved SOP."


def main() -> None:
    st.markdown("""
    <style>
    .block-container{max-width:1180px;padding-top:2.6rem;padding-bottom:4rem}
    h1{font-size:clamp(2.2rem,5vw,3.4rem);letter-spacing:-.06em;line-height:1.04}
    h2,h3{letter-spacing:-.025em}
    [data-testid="stMetricValue"]{font-variant-numeric:tabular-nums}
    [data-testid="stMetricLabel"]{font-size:.82rem;letter-spacing:.025em}
    .lab-summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1rem;
      margin:.4rem 0 1.4rem;padding:.9rem 0;border-block:1px solid rgba(120,120,120,.3)}
    .lab-summary dt{font-size:.82rem;line-height:1.25;margin:0 0 .3rem}
    .lab-summary dd{font-size:clamp(1.35rem,4vw,2.05rem);font-variant-numeric:tabular-nums;margin:0}
    .lab-overline{font-family:monospace;text-transform:uppercase;font-size:.74rem;
      letter-spacing:.15em;color:inherit;border-left:3px solid #0d9488;padding-left:.65rem}
    @media(max-width:600px){.block-container{padding-top:1.2rem;padding-left:1rem;padding-right:1rem}}
    </style>
    <p class="lab-overline">Revo / Laboratory engineering / 01</p>
    """, unsafe_allow_html=True)
    st.title("BioPrep Validator")
    st.write("Unit-aware calculations. Traceable reference data. A structured check before supervisor review.")
    st.caption(REVIEW)
    try:
        reagents, rules, provenance = _load_reference()
    except (FileNotFoundError, ValueError) as exc:
        st.error(f"Reference data unavailable: {exc}")
        st.stop()
    reagent_names = sorted(reagents)
    st.markdown(
        f"""<dl class="lab-summary" aria-label="Reference coverage">
        <div><dt>Reagent records</dt><dd>{len(reagents)}</dd></div>
        <div><dt>Reference rules</dt><dd>{sum(map(len, rules.values()))}</dd></div>
        <div><dt>Recipe templates</dt><dd>{len(list_buffer_names())}</dd></div>
        </dl>""", unsafe_allow_html=True,
    )
    tabs = st.tabs(["01 / Calculations", "02 / Recipes", "03 / Protocol review", "04 / Reference"])
    with tabs[0]:
        st.header("Calculation workbench")
        st.button("Load sodium chloride example", on_click=_demo, key="load_example")
        selected = st.selectbox("Reagent", reagent_names, key="reagent",
                                index=reagent_names.index("Tris base"))
        info = reagents[selected]
        mw = info["molecular_weight"]
        with st.container(border=True):
            st.subheader(selected)
            identity, storage, hazard = st.columns(3)
            identity.metric("Formula", info["formula"])
            storage.metric("Molecular weight", f"{mw:g} g/mol" if mw else "Not available")
            hazard.write(f"**Storage**\n\n{info['storage_temp']}")
            with st.expander("Reference record and hazard notes"):
                st.write(f"**Category:** {info['category']}")
                st.write(f"**GHS codes:** {info['ghs_hazard_codes']}")
                st.write(info["safety_notes"])
                st.caption("Curated reference, not a product-specific SDS.")
        left, right = st.columns(2)
        with left:
            with st.container(border=True):
                st.subheader("Solid mass")
                st.caption("m = C × V × molecular weight")
                amount_col, unit_col = st.columns([2, 1])
                molarity = amount_col.number_input("Target molarity", min_value=0.0, value=1.0,
                                           step=0.1, format="%.6g", key="mass_molarity")
                molarity_unit = unit_col.selectbox("Molarity unit", MOLAR_UNITS, key="mass_molarity_unit")
                amount_col, unit_col = st.columns([2, 1])
                volume = amount_col.number_input("Final volume", min_value=0.0, value=1000.0, step=10.0,
                                         format="%.6g", key="mass_volume")
                volume_unit = unit_col.selectbox("Volume unit", VOLUME_UNITS, key="mass_volume_unit")
                inputs = {"reagent": selected, "molarity": molarity, "molarity_unit": molarity_unit,
                          "volume": volume, "volume_unit": volume_unit}
                result = _record("mass_record", inputs, st.button("Calculate mass", key="calc_mass", type="primary"),
                                 lambda: calculate_mass_for_reagent(selected, molarity, molarity_unit, volume, volume_unit))
                if result:
                    st.metric("Calculated mass", f"{_fmt(result['mass_g'])} g")
                    st.write(f"Equivalent {_fmt(result['mass_mg'])} mg")
                    st.caption(f"Basis: {_fmt(result['molarity_M'])} mol/L × {_fmt(result['volume_L'])} L × {_fmt(result['molecular_weight'])} g/mol. Check bottle form and purity.")
                    _download_record("mass", inputs, result, provenance)
        with right:
            with st.container(border=True):
                st.subheader("Stock dilution")
                st.caption("C₁V₁ = C₂V₂; volume to final mark, not a solvent-volume instruction.")
                amount_col, unit_col = st.columns([2, 1])
                c1 = amount_col.number_input("Stock concentration (C₁)", min_value=0.0, value=1.0,
                                     format="%.6g", step=0.1, key="c1")
                c1u = unit_col.selectbox("Stock unit", MOLAR_UNITS + MASS_UNITS, key="c1_unit")
                amount_col, unit_col = st.columns([2, 1])
                c2 = amount_col.number_input("Target concentration (C₂)", min_value=0.0, value=0.1,
                                     format="%.6g", step=0.01, key="c2")
                c2u = unit_col.selectbox("Target unit", MOLAR_UNITS + MASS_UNITS, key="c2_unit")
                amount_col, unit_col = st.columns([2, 1])
                v2 = amount_col.number_input("Target final volume (V₂)", min_value=0.0, value=100.0,
                                     format="%.6g", step=1.0, key="v2")
                v2u = unit_col.selectbox("Final volume unit", VOLUME_UNITS, key="v2_unit")

                inputs = {"reagent": selected, "c1": c1, "c1_unit": c1u, "c2": c2,
                          "c2_unit": c2u, "v2": v2, "v2_unit": v2u}

                def dilution():
                    mass_only = c1u in MASS_UNITS and c2u in MASS_UNITS
                    unsuitable = (
                        info["formula"].lower() in {"protein", "polymer", "proprietary mixture"}
                        or info["category"].lower() in {"protein", "enzyme"} or mw is None
                    )
                    if not mass_only and unsuitable:
                        raise ValueError("A molar concentration is not supported for this reagent record. Use mass/volume units where appropriate.")
                    return calculate_dilution(c1, c1u, c2, c2u, v2, v2u,
                                              None if mass_only else mw)

                result = _record("dilution_record", inputs, st.button("Calculate dilution", key="calc_dilution", type="primary"), dilution)
                if result:
                    st.metric("Calculated stock volume", f"{_fmt(result['v1_ml'])} mL")
                    st.write(f"Target final volume: {_fmt(result['v2_ml'])} mL")
                    basis = result["concentration_basis"]
                    st.caption(f"Normalized stock: {_fmt(result['c1_normalized'])} {basis}; target: {_fmt(result['c2_normalized'])} {basis}.")
                    ratio = result["v1_ml"] / result["v2_ml"]
                    st.progress(min(1.0, max(0.0, ratio)), text=f"Stock share of target volume: {ratio:.1%}")
                    _download_record("dilution", inputs, result, provenance)

    with tabs[1]:
        st.header("Recipe review")
        st.caption("Existing reference templates scaled to a target volume. The template is not an approved SOP.")
        buffer = st.selectbox("Reference template", list_buffer_names())
        target = st.number_input("Target volume (mL)", min_value=0.0, value=1000.0, step=10.0, key="target_ml", format="%.6g")
        inputs = {"buffer_name": buffer, "target_ml": target}
        recipe = _record("recipe_record", inputs, st.button("Build recipe", key="build_recipe", type="primary"),
                         lambda: get_buffer_recipe(buffer, target))
        if recipe:
            st.subheader(f"{recipe['buffer_name']} / {_fmt(recipe['target_volume_ml'])} mL")
            st.dataframe([{"Component": c["name"], "Amount": c["amount"], "Unit": c["unit"], "Notes": c["notes"]}
                          for c in recipe["components"]], hide_index=True, width="stretch")
            with st.expander("Reference steps"):
                for i, step in enumerate(recipe["steps"], 1):
                    st.write(f"{i}. {step}")
                st.caption(REVIEW)
            a, b = st.columns(2)
            stem = recipe["buffer_name"].replace(" ", "_").replace("/", "-") + f"_{target:g}mL"
            a.download_button("Download recipe (.md)", _reagent_markdown(recipe, provenance), f"{stem}.md", "text/markdown")
            b.download_button("Download recipe (.csv)", _reagent_csv(recipe), f"{stem}.csv", "text/csv")
            _download_record("recipe", inputs, recipe, provenance)
    with tabs[2]:
        st.header("Protocol review")
        st.caption("Finite rule-based keyword matching; not an AI safety model or approval.")
        st.button("Load classroom review example", on_click=_protocol_demo, key="load_protocol_example")
        chosen = st.multiselect("Declared reagents", reagent_names, key="chosen")
        protocol = st.text_area("Draft protocol steps", height=180, key="protocol_text",
                                placeholder="Paste the draft for review; avoid confidential or identifiable material.")
        inputs = {"selected_reagents": list(chosen), "protocol_text": protocol}
        result = _record("review_record", inputs,
                         st.button("Review against rules", key="validate", type="primary"),
                         lambda: validate_protocol(chosen, protocol))
        if result:
            status = result["overall_status"]
            labels = {
                "RED": ("error", "HIGH — hold for supervisor review."),
                "YELLOW": ("warning", "MEDIUM — review required."),
                "ADVISORY": ("info", "ADVISORY — review the notes."),
                "NOT_ASSESSED": ("info", "NOT ASSESSED — no draft or reagents provided."),
                "NO_RULE_MATCHES": ("info", "NO RULE MATCHES — safety not established."),
            }
            level, message = labels[status]
            getattr(st, level)(message)
            for col, severity in zip(st.columns(4), ["HIGH", "MEDIUM", "LOW", "total"]):
                col.metric(severity.upper(), result["summary"][severity])
            recognised = result.get("recognised_reagents", [])
            st.write("**Recognised reagent references:** " + (", ".join(recognised) or "None"))
            st.caption("Recognition is limited to curated names and aliases; unlisted chemicals may be ignored.")
            for alert in result["alerts"]:
                with st.container(border=True):
                    st.markdown(f"**{alert['rule_id']} / {alert['severity']}**")
                    st.write(alert["warning_message"])
                    st.write("**Mitigation:** " + alert["mitigation_advice"])
                    if alert.get("matched_reagents"):
                        st.caption("Matched: " + ", ".join(alert["matched_reagents"]))
            report = generate_markdown_report(chosen, protocol, result)
            report += "\n## Reference file SHA-256\n\n" + "\n".join(
                f"- {name}: {digest}" for name, digest in provenance.items())
            st.download_button("Download reviewed draft (.md)", report,
                               file_name="bioprep_protocol_report.md", mime="text/markdown")
            st.caption("This report includes your draft text; review it before sharing.")
    with tabs[3]:
        st.header("Reference and limitations")
        st.caption("Local, version-controlled educational reference; not independently verified here against each current SDS.")
        st.dataframe([{"Reagent": n, "Formula": r["formula"], "MW (g/mol)": r["molecular_weight"],
                       "Category": r["category"], "Storage": r["storage_temp"], "GHS": r["ghs_hazard_codes"]}
                      for n, r in reagents.items()], hide_index=True, width="stretch")
        st.write("**Reference sources**: [PubChem](https://pubchem.ncbi.nlm.nih.gov/) · [OSHA laboratory safety](https://www.osha.gov/laboratory-safety) · the bottle-specific SDS and institutional SOP.")
        st.write("**Reproducibility**: SHA-256 identities for the exact data loaded in this session.")
        for filename, digest in provenance.items():
            st.caption(filename)
            st.code(digest, language=None)
        st.warning(REVIEW)
    st.divider()
    st.caption("BioPrep Validator • Muhammad Revo Akbar Alrasyid • Dalian University of Technology • [Source code](https://github.com/graenvao/bioprep-validator)")


if __name__ == "__main__":
    main()
