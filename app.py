"""BioPrep Validator — Streamlit app.

Tab 1: Molarity & Dilution Calculator (with reagent info card)
Tab 2: Standard Buffer & Media Recipe Builder
Tab 3: Protocol Compatibility and Step Checker (rule-based)

Run with:  streamlit run app.py
"""

from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.calculator import (
    calculate_dilution,
    calculate_mass_for_reagent,
    get_buffer_recipe,
    get_reagent_info,
    list_buffer_names,
    load_reagents,
)
from src.validator import generate_markdown_report, validate_protocol

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

st.set_page_config(page_title="BioPrep Validator", page_icon="🧪", layout="centered")


@st.cache_data
def _load_reagents_cached():
    return load_reagents(DATA_DIR / "reagents_db.csv")


def _reagent_markdown(recipe: dict) -> str:
    lines = [f"# {recipe['buffer_name']} — {recipe['target_volume_ml']:g} mL", ""]
    lines.append("| Component | Amount | Unit | Notes |")
    lines.append("|---|---|---|---|")
    for c in recipe["components"]:
        lines.append(f"| {c['name']} | {c['amount']} | {c['unit']} | {c['notes']} |")
    lines.append("")
    lines.append("## Steps")
    lines.append("")
    for i, step in enumerate(recipe["steps"], 1):
        lines.append(f"{i}. {step}")
    lines.append("")
    return "\n".join(lines)


def _fmt(value: float) -> str:
    """Adaptive significant-figure formatting; positive values never show as zero."""
    if value == 0:
        return "0"
    return f"{value:.4g}"


def _reagent_csv(recipe: dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["component", "amount", "unit", "notes"])
    for c in recipe["components"]:
        writer.writerow([c["name"], c["amount"], c["unit"], c["notes"]])
    return buf.getvalue()


def main() -> None:
    st.title("🧪 BioPrep Validator")
    st.caption(
        "Wet-Lab Calculator & Chemical Safety Protocol Checker — "
        "molarity / dilution, standard buffer & media recipes, and a "
        "rule-based protocol safety check."
    )

    try:
        reagents = _load_reagents_cached()
    except FileNotFoundError as exc:
        st.error(f"Reagents database not found: {exc}. Make sure data/reagents_db.csv exists next to app.py.")
        st.stop()

    reagent_names = sorted(reagents.keys())

    tab1, tab2, tab3 = st.tabs(
        [
            "Molarity & Dilution Calculator",
            "Buffer & Media Recipe Builder",
            "Protocol Safety Validator",
        ]
    )

    # ------------------------------------------------------------------ Tab 1
    with tab1:
        st.header("Molarity & Dilution Calculator")
        selected = st.selectbox("Choose a reagent", reagent_names, index=reagent_names.index("Tris base") if "Tris base" in reagent_names else 0)
        info = get_reagent_info(selected) or reagents[selected]

        with st.container(border=True):
            st.subheader(f"ℹ️ {info['reagent_name']}")
            col_a, col_b = st.columns(2)
            with col_a:
                st.write(f"**Formula:** {info['formula']}")
                mw = info["molecular_weight"]
                st.write(f"**Molecular weight:** {mw if mw is not None else 'N/A'} g/mol")
                st.write(f"**Category:** {info['category']}")
            with col_b:
                st.write(f"**Storage:** {info['storage_temp']}")
                st.write(f"**GHS codes:** {info['ghs_hazard_codes']}")
            st.write(f"**Safety notes:** {info['safety_notes']}")
            if mw is None or info["formula"].lower() in ("protein", "polymer", "proprietary mixture"):
                st.warning(
                    "Molarity-based mass calculation is not meaningful for this reagent "
                    "(protein / polymer / proprietary mixture, or MW is N/A). "
                    "Use % w/v or mg/mL instead."
                )

        st.subheader("Mass calculator — how much solid do I weigh out?")
        col1, col2 = st.columns(2)
        with col1:
            molarity = st.number_input("Target molarity", min_value=0.0, value=1.0, step=0.1, format="%.4f", key="mass_molarity")
            molarity_unit = st.selectbox("Molarity unit", ["M", "mM", "uM", "nM"], key="mass_molarity_unit")
        with col2:
            volume = st.number_input("Final volume", min_value=0.0, value=1000.0, step=10.0, key="mass_volume")
            volume_unit = st.selectbox("Volume unit", ["mL", "L", "uL"], key="mass_volume_unit")
        if st.button("Calculate mass", key="calc_mass"):
            try:
                result = calculate_mass_for_reagent(selected, molarity, molarity_unit, volume, volume_unit)
                st.success(f"Weigh out **{_fmt(result['mass_g'])} g ({_fmt(result['mass_mg'])} mg)** of {selected}. Check the bottle form/hydrate matches the database entry.")
                st.metric("Molecular weight used", f"{result['molecular_weight']} g/mol")
                st.metric("Mass", f"{_fmt(result['mass_g'])} g")
            except ValueError as exc:
                st.error(str(exc))

        st.subheader("Dilution calculator — C₁V₁ = C₂V₂")
        c1, c1u = st.columns(2)
        with c1:
            stock_conc = st.number_input("Stock concentration (C₁)", min_value=0.0, value=1.0, step=0.1, format="%.4f", key="c1")
            stock_unit = st.selectbox("Stock unit", ["M", "mM", "uM", "nM", "mg/mL", "ug/mL", "% (w/v)"], key="c1_unit")
        with c1u:
            target_conc = st.number_input("Target concentration (C₂)", min_value=0.0, value=0.1, step=0.01, format="%.4f", key="c2")
            target_unit = st.selectbox("Target unit", ["M", "mM", "uM", "nM", "mg/mL", "ug/mL", "% (w/v)"], key="c2_unit")
        v2, v2u = st.columns(2)
        with v2:
            final_vol = st.number_input("Final volume (V₂)", min_value=0.0, value=100.0, step=1.0, key="v2")
        with v2u:
            final_vol_unit = st.selectbox("Final volume unit", ["mL", "L", "uL"], key="v2_unit")
        if st.button("Calculate dilution", key="calc_dilution"):
            try:
                mw = info["molecular_weight"]
                # Mass-based units need a MW; molar-only conversions do not.
                needs_mw = stock_unit in ("mg/mL", "ug/mL", "% (w/v)") or target_unit in ("mg/mL", "ug/mL", "% (w/v)")
                if needs_mw and mw is None:
                    raise ValueError("This conversion needs a molecular weight, but it is N/A for the selected reagent.")
                result = calculate_dilution(stock_conc, stock_unit, target_conc, target_unit, final_vol, final_vol_unit, mw)
                st.success(f"Take **{_fmt(result['v1_ml'])} mL** of stock and make up to {_fmt(result['v2_ml'])} mL.")
                st.metric("Stock volume (V₁)", f"{_fmt(result['v1_ml'])} mL")
                st.caption(f"C₁ = {result['c1_M']:.6g} M, C₂ = {result['c2_M']:.6g} M, V₂ = {result['v2_ml']:.2f} mL")
            except ValueError as exc:
                st.error(str(exc))

    # ------------------------------------------------------------------ Tab 2
    with tab2:
        st.header("Standard Buffer & Media Recipe Builder")
        buffer_name = st.selectbox("Choose a buffer / medium", list_buffer_names())
        target_ml = st.number_input("Target volume (mL)", min_value=0.0, value=1000.0, step=10.0, key="target_ml")
        if st.button("Build recipe", key="build_recipe"):
            try:
                recipe = get_buffer_recipe(buffer_name, target_ml)
                st.success(f"{recipe['buffer_name']} — {recipe['target_volume_ml']:g} mL")
                st.table(
                    [
                        {"Component": c["name"], "Amount": c["amount"], "Unit": c["unit"], "Notes": c["notes"]}
                        for c in recipe["components"]
                    ]
                )
                st.subheader("Steps")
                for i, step in enumerate(recipe["steps"], 1):
                    st.write(f"{i}. {step}")
                st.download_button(
                    "Download recipe (.md)",
                    data=_reagent_markdown(recipe),
                    file_name=f"{recipe['buffer_name'].replace(' ', '_').replace('/', '-')}_{int(recipe['target_volume_ml'])}mL.md",
                    mime="text/markdown",
                )
                st.download_button(
                    "Download recipe (.csv)",
                    data=_reagent_csv(recipe),
                    file_name=f"{recipe['buffer_name'].replace(' ', '_').replace('/', '-')}_{int(recipe['target_volume_ml'])}mL.csv",
                    mime="text/csv",
                )
            except ValueError as exc:
                st.error(str(exc))

    # ------------------------------------------------------------------ Tab 3
    with tab3:
        st.header("Protocol Compatibility and Step Checker")
        st.caption(
            "Rule-based check against safety_rules.json (incompatibility + "
            "mixing order). It is not an AI model and does not replace SDS / EHS review."
        )
        chosen = st.multiselect("Select reagents used in this protocol", reagent_names)
        protocol_text = st.text_area(
            "Draft protocol steps",
            height=180,
            placeholder="e.g.\n1. Dissolve Tris base in 800 mL water.\n2. Add water to concentrated acid...\n3. Add enzyme last...",
        )
        if st.button("Validate protocol", key="validate"):
            st.session_state["validation_result"] = validate_protocol(chosen, protocol_text)
            st.session_state["validation_inputs"] = (list(chosen), protocol_text)
        if "validation_result" in st.session_state:
            result = st.session_state["validation_result"]
            chosen, protocol_text = st.session_state["validation_inputs"]
            summary = result["summary"]
            overall = result["overall_status"]
            if overall == "RED":
                st.error(f"🔴 RED — {summary['HIGH']} HIGH alert(s). Stop and fix before proceeding.")
            elif overall == "YELLOW":
                st.warning(f"🟡 YELLOW — {summary['MEDIUM']} MEDIUM alert(s). Review before proceeding.")
            elif overall == "ADVISORY":
                st.info(f"🔵 ADVISORY — {summary['LOW']} LOW alert(s).")
            elif overall == "NOT_ASSESSED":
                st.info("⚪ NOT ASSESSED — select reagents or enter protocol steps.")
            else:
                st.info("⚪ NO RULE MATCHES — safety has not been established. Review the SDS and institutional procedures.")
            col_h, col_m, col_l, col_t = st.columns(4)
            col_h.metric("HIGH", summary["HIGH"])
            col_m.metric("MEDIUM", summary["MEDIUM"])
            col_l.metric("LOW", summary["LOW"])
            col_t.metric("Total", summary["total"])
            for alert in result["alerts"]:
                msg = f"**{alert['rule_id']} — {alert['severity']}**\n\n{alert['warning_message']}\n\nMitigation: {alert['mitigation_advice']}"
                if alert["severity"] == "HIGH":
                    st.error(msg)
                elif alert["severity"] == "MEDIUM":
                    st.warning(msg)
                else:
                    st.info(msg)
            report = generate_markdown_report(chosen, protocol_text, result)
            st.download_button(
                "Download protocol report (.md)",
                data=report,
                file_name="bioprep_protocol_report.md",
                mime="text/markdown",
            )


if __name__ == "__main__":
    main()
