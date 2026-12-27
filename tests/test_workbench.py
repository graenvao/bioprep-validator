from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.calculator import calculate_dilution, calculate_mass, get_buffer_recipe

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_mass_only_basis_is_not_molar():
    result = calculate_dilution(10, "% (w/v)", 1, "mg/mL", 100, "mL")
    assert result["concentration_basis"] == "g/L"
    assert result["c1_normalized"] == 100
    assert result["c2_normalized"] == 1
    assert result["c1_M"] is None
    assert result["v1_ml"] == pytest.approx(1)


def test_nonfinite_result_is_rejected():
    with pytest.raises(ValueError):
        calculate_mass(1e308, "M", 10, "L", 58.44)
    with pytest.raises(ValueError):
        calculate_dilution(1e308, "% (w/v)", 1, "mg/mL", 100, "mL")
    with pytest.raises(ValueError):
        get_buffer_recipe("1X PBS", 5e-324)


def test_actual_workbench_persistence_and_stale_results():
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    at.button(key="load_example").click().run()
    assert at.selectbox(key="reagent").value == "NaCl"
    at.button(key="calc_mass").click().run()
    assert not at.exception
    assert any(m.label == "Calculated mass" and m.value == "0.5844 g" for m in at.metric)
    at.button(key="calc_dilution").click().run()
    assert any(m.label == "Calculated mass" for m in at.metric)
    assert any(m.label == "Calculated stock volume" and m.value == "10 mL" for m in at.metric)
    at.number_input(key="mass_volume").set_value(200).run()
    assert not any(m.label == "Calculated mass" for m in at.metric)
    assert any("Inputs changed" in x.value for x in at.info)
    at.button(key="calc_mass").click().run()
    assert any(m.label == "Calculated mass" and m.value == "1.1688 g" for m in at.metric)
    assert not at.exception
    at.button(key="build_recipe").click().run()
    assert not at.exception
    assert len(at.get("download_button")) == 5
    at.number_input(key="target_ml").set_value(500).run()
    assert len(at.get("download_button")) == 2


def test_mass_only_dilution_of_mixture_and_protocol_invalidation():
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at.selectbox(key="reagent").set_value("BSA").run()
    at.selectbox(key="c1_unit").set_value("mg/mL").run()
    at.selectbox(key="c2_unit").set_value("ug/mL").run()
    at.number_input(key="c2").set_value(100).run()
    at.button(key="calc_dilution").click().run()
    assert any(m.label == "Calculated stock volume" and m.value == "10 mL" for m in at.metric)
    assert any("g/L" in x.value for x in at.caption)
    at.button(key="load_protocol_example").click().run()
    at.button(key="validate").click().run()
    assert not at.exception
    assert any("NO RULE MATCHES" in x.value and "not established" in x.value for x in at.info)
    at.text_area(key="protocol_text").set_value("Different classroom draft.").run()
    assert not any("NO RULE MATCHES" in x.value for x in at.info)
    assert any("Inputs changed" in x.value for x in at.info)
