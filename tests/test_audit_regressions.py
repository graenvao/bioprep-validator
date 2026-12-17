import pytest

from src.calculator import calculate_dilution, calculate_mass, calculate_mass_for_reagent, get_buffer_recipe
from src.validator import validate_protocol


@pytest.mark.parametrize("reagents", [
    ["Sodium Azide", "Acetic Acid"],
    ["Sodium Azide", "Chloroform"],
    ["Sodium Hypochlorite (Bleach)", "Isopropanol"],
    ["Sodium Hypochlorite (Bleach)", "DTT"],
    ["Bleach", "HCl"],
    ["NaN3", "HCl"],
])
def test_high_risk_pairs_are_red(reagents):
    assert validate_protocol(reagents, "")["overall_status"] == "RED"


def test_no_false_substring_alerts():
    result = validate_protocol(["Ethanol", "Methanol"], "")
    assert result["alerts"] == []
    assert result["overall_status"] == "NO_RULE_MATCHES"
    assert result["safe"] is False


def test_empty_and_low_statuses_are_not_green():
    assert validate_protocol([], "")["overall_status"] == "NOT_ASSESSED"
    assert validate_protocol([], "Add glycerol first")["overall_status"] == "ADVISORY"


def test_protocol_text_reagents_are_checked():
    result = validate_protocol([], "Mix sodium azide and hydrochloric acid.")
    assert result["overall_status"] == "RED"


def test_negation_and_direction():
    assert validate_protocol([], "Never add water to acid.")["alerts"] == []
    assert validate_protocol([], "Add water into concentrated HCl")["overall_status"] == "RED"
    assert validate_protocol([], "Add APS before TEMED.")["alerts"] == []


def test_calculator_rejects_nonfinite_and_liquid_weighing():
    with pytest.raises(ValueError):
        calculate_mass(float("nan"), "M", 100, "mL", 58.44)
    with pytest.raises(ValueError):
        calculate_mass_for_reagent("Hydrochloric Acid", 1, "M", 100, "mL")


def test_mass_to_mass_dilution_needs_no_mw():
    result = calculate_dilution(10, "% (w/v)", 1, "% (w/v)", 100, "mL")
    assert result["v1_ml"] == pytest.approx(10)


def test_recipe_steps_and_precision_scale():
    recipe = get_buffer_recipe("1X PBS", 100)
    assert "~80 mL" in recipe["steps"][0]
    small = get_buffer_recipe("1X PBS", 1)
    assert all(component["amount"] > 0 for component in small["components"])
