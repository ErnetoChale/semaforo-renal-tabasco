from dataclasses import replace
from datetime import date, timedelta
import math
import pytest
from renal.domain import Inputs, calculate, classify, precision_note

@pytest.fixture
def inputs():
    return Inputs(50, 110.0, 180.0, 7.2, 68.0, 160.0, date.today().isoformat())

@pytest.mark.parametrize("tyg,creatinine,expected", [(9.059999, 8.75999, "nutrition"), (9.06, 8.75999, "muscular"), (9.06, 8.76, "metabolic"), (9.059999, 8.76, "reference")])
def test_threshold_inclusion(tyg, creatinine, expected):
    assert classify(tyg, creatinine) == expected

def test_calculations_and_version(inputs):
    result = calculate(inputs)
    assert result["tyg"] == pytest.approx(math.log(9900))
    assert result["bmi"] == pytest.approx(26.5625)
    assert result["method_version"] == "cohorte-2.0"

@pytest.mark.parametrize("field,value", [("age", None), ("age", 1.5), ("glucose", float("nan")), ("triglycerides", float("inf")), ("creatinine", 0), ("weight", -3), ("height", 0), ("glucose", True), ("glucose", 1001), ("evaluated_on", "invalid")])
def test_bad_inputs_rejected(inputs, field, value):
    with pytest.raises(ValueError):
        calculate(replace(inputs, **{field: value}))

def test_future_date_rejected(inputs):
    with pytest.raises(ValueError, match="futuro"):
        calculate(replace(inputs, evaluated_on=(date.today()+timedelta(days=1)).isoformat()))

def test_rounding_does_not_change_classification():
    assert classify(9.059999, 8.4) == "nutrition"
    assert "inferior" in precision_note(9.059999, 9.06, 3)

def test_profiles_are_descriptive_and_complete():
    from renal.domain import GENERAL_LINKS, LINKS, STRATA
    assert {k: s["symbol"] for k, s in STRATA.items()} == {"muscular": "A", "nutrition": "B", "metabolic": "C", "reference": "D"}
    assert all(s["title"] and s["label"] and s["detail"] for s in STRATA.values())
    assert len({s["color"] for s in STRATA.values()}) == 1  # el color no jerarquiza
    assert all(LINKS[k][2].startswith("https://") for k in GENERAL_LINKS)

def test_no_diagnostic_or_priority_labels_remain():
    from pathlib import Path
    root = Path(__file__).parents[1]
    text = " ".join(p.read_text(encoding="utf-8").lower() for p in [root / "app.py", *sorted((root / "renal").glob("*.py"))])
    for term in ["sarcopenia", "desgaste nutricional", "obesidad muscular", "músculo protegido", "prioridad alta", "prioridad moderada", "acción sugerida"]:
        assert term not in text, term
