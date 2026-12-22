"""Matriz de perfiles, relación con los cortes y enlaces de divulgación."""
from html import escape

import streamlit as st

from renal.domain import CREATININE_CUTOFF, GENERAL_LINKS, LINKS, SCOPE_NOTE, STRATA, TYG_CUTOFF


def visible_value(value, cutoff, decimals=2):
    """Valor y su relación con el corte. Añade cifras si el redondeo coincide con el corte."""
    if value != cutoff and round(value, decimals) == cutoff:
        while decimals < 12 and round(value, decimals) == cutoff:
            decimals += 1
        decimals = max(decimals, 5)
    return f"{value:.{decimals}f} ({'≥' if value >= cutoff else '<'} {cutoff:g})"


def metrics_html(tyg, creatinine, tyg_cutoff=TYG_CUTOFF, creatinine_cutoff=CREATININE_CUTOFF):
    return (f'<div class="tl-metrics"><span>TyG <b>{escape(visible_value(tyg, tyg_cutoff))}</b></span>'
            f'<span>Creatinina <b>{escape(visible_value(creatinine, creatinine_cutoff))}</b> mg/dL</span></div>')


def matrix(active):
    """Filas: TyG alto y bajo. Columnas: creatinina baja y alta. Un solo color, sin jerarquía."""
    cells = "".join(f'<span class="pf-cell{" on" if key == active else ""}">{info["symbol"]}</span>' for key, info in STRATA.items())
    return (f'<div class="pf-wrap" role="img" aria-label="{escape(STRATA[active]["title"])}: {escape(STRATA[active]["detail"])}">'
            '<div class="pf-cols"><span>Creat. baja</span><span>Creat. alta</span></div>'
            f'<div class="pf-row"><div class="pf-rows"><span>TyG alto</span><span>TyG bajo</span></div><div class="pf-grid">{cells}</div></div></div>')


def result_card(active, eyebrow, metrics=""):
    info = STRATA[active]
    return (f'<div class="tl-result" style="--lamp:{info["color"]}">{matrix(active)}'
            f'<div class="tl-body"><div class="tl-eyebrow">{escape(eyebrow)}</div><h2>{escape(info["title"])}</h2>'
            f'<span class="tl-label">{escape(info["label"])}</span>{metrics}<p>{escape(info["detail"])} '
            'La letra solo describe la posición de tus valores; no indica gravedad.</p></div></div>')


def guide():
    """Alcance y lecturas generales, iguales para todos los perfiles."""
    st.warning(SCOPE_NOTE)
    cards = "".join(
        f'<a class="tl-link" href="{escape(LINKS[k][2])}" target="_blank" rel="noopener noreferrer">'
        f'<strong>{escape(LINKS[k][0])}</strong><small>{escape(LINKS[k][1])} ↗</small></a>' for k in GENERAL_LINKS)
    st.markdown(f'<div class="tl-read">📚 Lecturas generales en español</div><div class="tl-links">{cards}</div>', unsafe_allow_html=True)


def summary_text(active):
    info = STRATA[active]
    lines = [f'{info["title"]}: {info["label"]}', info["detail"], "La letra no indica gravedad ni prioridad.", "", SCOPE_NOTE, "", "Lecturas generales:"]
    return "\n".join(lines + [f"  - {LINKS[k][0]} ({LINKS[k][1]}): {LINKS[k][2]}" for k in GENERAL_LINKS])
