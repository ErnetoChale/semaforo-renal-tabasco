"""Casos límite: valor visible y resultado obsoleto."""
import pytest
from renal.domain import calculate_tyg
from renal.semaforo_view import visible_value
from test_public import public_app

CASOS = [(150, 8.40, "muscular"), (100, 8.40, "nutrition"), (150, 8.50, "metabolic"), (100, 8.50, "reference"),
         (132.6, 8.49, "nutrition"), (132.7, 8.49, "muscular"), (132.7, 8.50, "metabolic"), (132.6, 8.50, "reference")]

def calcular(at, tg, creat):
    at.number_input[0].set_value(100.0); at.number_input[1].set_value(float(tg)); at.number_input[2].set_value(float(creat))
    at.checkbox[0].check()
    return next(b for b in at.button if b.label == "Ver mi semáforo").click().run()

@pytest.mark.parametrize("tg,creat,perfil", CASOS)
def test_ocho_casos(monkeypatch, tg, creat, perfil):
    at = calcular(public_app(monkeypatch), tg, creat)
    assert not at.exception and at.session_state["public_result"]["light"] == perfil

def test_redondeo_distingue_los_dos_lados_del_corte():
    assert visible_value(calculate_tyg(100, 132.6), 8.8) == "8.79936 (< 8.8)"
    assert visible_value(calculate_tyg(100, 132.7), 8.8) == "8.80011 (≥ 8.8)"
    assert visible_value(8.8, 8.8) == "8.80 (≥ 8.8)"

def test_editar_invalida_el_resultado(monkeypatch):
    at = calcular(public_app(monkeypatch), 150, 8.40)
    # Fuera de un formulario, el navegador avisa cada edición sin pulsar el botón.
    assert all(w.proto.form_id == "" for w in at.number_input)
    at.number_input[1].set_value(100.0).run()
    assert "public_result" not in at.session_state and any("Modificaste un dato" in i.value for i in at.info)
