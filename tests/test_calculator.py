"""Unit tests for src/calculator.py (BioPrep Validator, PROMPT 2).

Run with:  python -m pytest tests/test_calculator.py -v
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.calculator import (
    calculate_dilution,
    calculate_mass,
    calculate_mass_for_reagent,
    convert_concentration,
    from_molar,
    get_buffer_recipe,
    get_molecular_weight,
    get_reagent_info,
    list_buffer_names,
    load_reagents,
    to_molar,
)


# ---------------------------------------------------------------- load_reagents
def test_load_reagents_count_and_tris():
    reagents = load_reagents()
    assert len(reagents) == 35
    assert "Tris base" in reagents
    assert reagents["Tris base"]["molecular_weight"] == pytest.approx(121.14)
    assert reagents["NaCl"]["molecular_weight"] == pytest.approx(58.44)
    assert reagents["SYBR Safe"]["molecular_weight"] is None


def test_get_molecular_weight_and_info():
    assert get_molecular_weight("NaCl") == pytest.approx(58.44)
    assert get_molecular_weight("tris base") == pytest.approx(121.14)  # case-insensitive
    assert get_molecular_weight("Unknown Reagent XYZ") is None
    assert get_molecular_weight("SYBR Safe") is None
    info = get_reagent_info("SDS")
    assert info is not None
    assert info["formula"] == "C12H25NaO4S"
    assert info["storage_temp"] == "Room temperature"
    assert get_reagent_info("No Such Reagent") is None


# ------------------------------------------------------- convert_concentration
def test_convert_molar_units():
    assert convert_concentration(1, "M", "mM") == pytest.approx(1000)
    assert convert_concentration(1000, "mM", "M") == pytest.approx(1)
    assert convert_concentration(1, "mM", "uM") == pytest.approx(1000)
    assert convert_concentration(1, "uM", "nM") == pytest.approx(1000)
    assert convert_concentration(500, "nM", "uM") == pytest.approx(0.5)
    assert convert_concentration(2.5, "M", "mM") == pytest.approx(2500)


def test_convert_mass_to_molar_with_mw():
    # NaCl, MW 58.44: 58.44 mg/mL == 1 M
    assert convert_concentration(58.44, "mg/mL", "M", 58.44) == pytest.approx(1.0)
    assert convert_concentration(1, "M", "mg/mL", 58.44) == pytest.approx(58.44)
    # Tris, MW 121.14: 121.14 mg/mL == 1 M
    assert convert_concentration(121.14, "mg/mL", "M", 121.14) == pytest.approx(1.0)
    assert convert_concentration(1, "M", "mg/mL", 121.14) == pytest.approx(121.14)
    # ug/mL: 58440 ug/mL NaCl == 1 M
    assert convert_concentration(58440, "ug/mL", "M", 58.44) == pytest.approx(1.0)
    assert convert_concentration(1, "M", "ug/mL", 58.44) == pytest.approx(58440)


def test_convert_percent_wv():
    # 1% w/v == 10 mg/mL; NaCl 1% == 10 / 58.44 M
    assert convert_concentration(1, "%", "mg/mL") == pytest.approx(10.0)
    assert convert_concentration(10, "mg/mL", "%") == pytest.approx(1.0)
    assert convert_concentration(1, "%", "M", 58.44) == pytest.approx(10 / 58.44)
    assert convert_concentration(5, "%", "mg/mL", 58.44) == pytest.approx(50.0)


def test_convert_errors():
    with pytest.raises(ValueError):
        convert_concentration(10, "mg/mL", "M")  # no MW
    with pytest.raises(ValueError):
        convert_concentration(1, "M", "mg/mL")  # no MW
    with pytest.raises(ValueError):
        convert_concentration(-1, "M", "mM")
    with pytest.raises(ValueError):
        convert_concentration(1, "M", "furlongs")
    with pytest.raises(ValueError):
        to_molar(5, "mg/mL", None)
    with pytest.raises(ValueError):
        from_molar(1, "%", None)


def test_to_from_molar_helpers():
    assert to_molar(1, "M") == pytest.approx(1.0)
    assert to_molar(250, "mM") == pytest.approx(0.25)
    assert from_molar(0.25, "mM") == pytest.approx(250)
    assert from_molar(1, "mg/mL", 58.44) == pytest.approx(58.44)


# ------------------------------------------------------------------ dilution
def test_dilution_standard():
    # 1 M stock -> 100 mM final, 100 mL final -> 10 mL stock
    r = calculate_dilution(1, "M", 100, "mM", 100, "mL")
    assert r["v1_ml"] == pytest.approx(10.0)
    assert r["c1_M"] == pytest.approx(1.0)
    assert r["c2_M"] == pytest.approx(0.1)
    assert r["v2_ml"] == pytest.approx(100.0)


def test_dilution_mm_um_and_litres():
    # 10 mM stock -> 100 uM final, 50 mL -> 0.5 mL stock
    r = calculate_dilution(10, "mM", 100, "uM", 50, "mL")
    assert r["v1_ml"] == pytest.approx(0.5)
    # V2 given in litres: 1 M -> 0.5 M, 1 L -> 0.5 L = 500 mL
    r = calculate_dilution(1, "M", 0.5, "M", 1, "L")
    assert r["v1_ml"] == pytest.approx(500.0)
    assert r["v2_ml"] == pytest.approx(1000.0)


def test_dilution_with_mass_units_and_mw():
    # Stock 58.44 mg/mL NaCl (= 1 M) -> 100 mM, 100 mL -> 10 mL
    r = calculate_dilution(58.44, "mg/mL", 100, "mM", 100, "mL", molecular_weight=58.44)
    assert r["v1_ml"] == pytest.approx(10.0)


def test_dilution_errors():
    with pytest.raises(ValueError):
        calculate_dilution(0.1, "M", 1, "M", 100, "mL")  # C2 > C1
    with pytest.raises(ValueError):
        calculate_dilution(1, "M", 0.1, "M", 0, "mL")  # V2 <= 0
    with pytest.raises(ValueError):
        calculate_dilution(1, "M", 0.1, "M", -10, "mL")
    with pytest.raises(ValueError):
        calculate_dilution(-1, "M", 0.1, "M", 100, "mL")


# ---------------------------------------------------------------------- mass
def test_calculate_mass_tris_1m_1l():
    r = calculate_mass(1, "M", 1, "L", 121.14)
    assert r["mass_g"] == pytest.approx(121.14)
    assert r["mass_mg"] == pytest.approx(121140.0)


def test_calculate_mass_edta_half_molar():
    # 0.5 M EDTA free acid (292.24) in 500 mL = 73.06 g
    r = calculate_mass(0.5, "M", 500, "mL", 292.24)
    assert r["mass_g"] == pytest.approx(73.06)


def test_calculate_mass_mm_units():
    # 100 mM NaCl in 100 mL = 0.5844 g
    r = calculate_mass(100, "mM", 100, "mL", 58.44)
    assert r["mass_g"] == pytest.approx(0.5844)


def test_calculate_mass_errors():
    with pytest.raises(ValueError):
        calculate_mass(1, "M", 1, "L", None)
    with pytest.raises(ValueError):
        calculate_mass(-1, "M", 1, "L", 58.44)
    with pytest.raises(ValueError):
        calculate_mass(1, "M", 0, "L", 58.44)


def test_calculate_mass_for_reagent_nacl():
    r = calculate_mass_for_reagent("NaCl", 1, "M", 100, "mL")
    assert r["molecular_weight"] == pytest.approx(58.44)
    assert r["mass_g"] == pytest.approx(5.844)
    assert r["reagent_name"] == "NaCl"


def test_calculate_mass_for_reagent_tris():
    r = calculate_mass_for_reagent("Tris base", 1, "M", 1, "L")
    assert r["mass_g"] == pytest.approx(121.14)


def test_calculate_mass_for_reagent_protein_and_unknown():
    for bad in ("BSA", "Lysozyme", "Proteinase K", "Agarose", "SYBR Safe"):
        with pytest.raises(ValueError):
            calculate_mass_for_reagent(bad, 1, "M", 100, "mL")
    with pytest.raises(ValueError):
        calculate_mass_for_reagent("Not A Reagent", 1, "M", 100, "mL")


# ------------------------------------------------------------------- recipes
def test_buffer_recipe_names():
    assert set(list_buffer_names()) == {
        "1X PBS",
        "1M Tris-HCl pH 8.0",
        "0.5M EDTA pH 8.0",
        "1X TAE",
        "LB Broth",
    }


def test_recipe_pbs_scaling():
    r1000 = get_buffer_recipe("1X PBS", 1000)
    by_name = {c["name"]: c for c in r1000["components"]}
    assert by_name["NaCl"]["amount"] == pytest.approx(8.0)
    assert by_name["KCl"]["amount"] == pytest.approx(0.2)
    assert by_name["Na2HPO4"]["amount"] == pytest.approx(1.44)
    assert by_name["KH2PO4"]["amount"] == pytest.approx(0.24)
    assert len(r1000["steps"]) >= 2

    r500 = get_buffer_recipe("1X PBS", 500)
    by_name500 = {c["name"]: c for c in r500["components"]}
    assert by_name500["NaCl"]["amount"] == pytest.approx(4.0)
    assert by_name500["Na2HPO4"]["amount"] == pytest.approx(0.72)

    r100 = get_buffer_recipe("PBS", 100)  # alias, case-insensitive
    by_name100 = {c["name"]: c for c in r100["components"]}
    assert by_name100["NaCl"]["amount"] == pytest.approx(0.8)


def test_recipe_tris_and_edta():
    r = get_buffer_recipe("1M Tris-HCl pH 8.0", 1000)
    assert r["components"][0]["amount"] == pytest.approx(121.14)
    assert r["components"][0]["name"] == "Tris base"

    r = get_buffer_recipe("0.5M EDTA pH 8.0", 500)
    # 186.12 g/L Na2EDTA.2H2O, so 500 mL -> 93.06 g
    assert r["components"][0]["amount"] == pytest.approx(93.06)
    assert "186.12" in r["components"][0]["notes"] or "disodium" in r["components"][0]["notes"].lower()


def test_recipe_tae_and_lb():
    r = get_buffer_recipe("1X TAE", 1000)
    by_name = {c["name"]: c for c in r["components"]}
    assert by_name["Tris base"]["amount"] == pytest.approx(4.84)
    assert by_name["Acetic Acid"]["amount"] == pytest.approx(1.142)
    assert by_name["Acetic Acid"]["unit"] == "mL"
    assert by_name["0.5M EDTA pH 8.0"]["amount"] == pytest.approx(2.0)

    r = get_buffer_recipe("LB Broth", 100)
    by_name = {c["name"]: c for c in r["components"]}
    assert by_name["Tryptone"]["amount"] == pytest.approx(1.0)
    assert by_name["Yeast Extract"]["amount"] == pytest.approx(0.5)
    assert by_name["NaCl"]["amount"] == pytest.approx(1.0)


def test_recipe_errors():
    with pytest.raises(ValueError):
        get_buffer_recipe("1X PBS", 0)
    with pytest.raises(ValueError):
        get_buffer_recipe("1X PBS", -100)
    with pytest.raises(ValueError):
        get_buffer_recipe("Magic Buffer", 1000)
