import base64
import re
import pytest
from renal.domain import CREATININE_CUTOFF, STRATA, TYG_CUTOFF, classify
from renal.stability import _table, map_image, percent, probabilities, stability, stability_panel

@pytest.mark.parametrize("tyg,creatinine", [(7.0, 2.0), (9.06, 8.76), (8.95, 8.5), (9.2, 9.6), (10.5, 15.0), (12.0, 40.0)])
def test_probabilities_are_complete(tyg, creatinine):
    values = probabilities(tyg, creatinine)
    assert set(values) == set(STRATA)
    assert all(0 <= v <= 1 for v in values.values())
    assert sum(values.values()) == pytest.approx(1, abs=.001)

def test_far_values_are_firm_and_borderline_values_are_not():
    for tyg, creatinine in [(8.0, 4.0), (10.0, 4.0), (8.0, 14.0), (10.0, 14.0)]:
        assert stability(tyg, creatinine) > .99
    assert stability(TYG_CUTOFF, CREATININE_CUTOFF) < .6

def test_far_values_agree_with_classification():
    for tyg, creatinine in [(8.0, 4.0), (10.0, 4.0), (8.0, 14.0), (10.0, 14.0)]:
        values = probabilities(tyg, creatinine)
        assert max(values, key=values.get) == classify(tyg, creatinine)

def test_table_holds_only_aggregates():
    data = _table()
    assert set(data) == {"metodo", "remuestreos", "semilla", "n", "tyg", "creatinina", "F_tyg", "F_creatinina", "F_conjunta"}
    for row in data["F_conjunta"]:
        assert row == sorted(row)

def test_text_avoids_false_precision():
    assert percent(1.0) == "más de 95 %" and percent(0.0) == "menos de 5 %" and percent(.62) == "cerca de 60 %"

def test_map_is_accessible_and_marks_every_evaluation():
    html = map_image([(8.5, 7.0), (9.0, 8.0), (9.4, 9.5)], "Evaluación más reciente")
    assert "Perfil C" in re.search(r'alt="([^"]+)"', html)[1]
    svg = base64.b64decode(re.search(r"svg\+xml;base64,([^\"]+)", html)[1]).decode()
    assert "<polyline" in svg and svg.count("<circle") == 4 and "prefers-reduced-motion" in svg
    assert "Perfil en duda" in stability_panel(9.0, 8.5) and "Perfil firme" in stability_panel(10.0, 14.0)
