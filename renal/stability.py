"""Estabilidad del perfil: con qué frecuencia se conserva al remuestrear la muestra de referencia.

`estabilidad.json` guarda solo frecuencias acumuladas de las medianas en 10 000 remuestreos
(bootstrap, semilla 2026, n = 82). No contiene datos de pacientes. Mide la incertidumbre de los
cortes por el tamaño de la muestra; no mide el error del laboratorio ni la validez clínica.
"""
import base64
from bisect import bisect_right
from functools import lru_cache
from html import escape
import io
import json
from pathlib import Path

from PIL import Image

from renal.domain import CREATININE_CUTOFF, METHOD_VERSION, STRATA, TYG_CUTOFF, classify

FIRM = 0.90
X_RANGE, Y_RANGE = (7.0, 11.0), (0.0, 20.0)


@lru_cache(maxsize=1)
def _table():
    data = json.loads((Path(__file__).parent / "estabilidad.json").read_text(encoding="utf-8"))
    if data["metodo"] != METHOD_VERSION:
        raise RuntimeError("La tabla de estabilidad no corresponde a la versión del método.")
    return data


def _position(grid, value):
    value = min(max(value, grid[0]), grid[-1])
    i = min(bisect_right(grid, value) - 1, len(grid) - 2)
    return i, (value - grid[i]) / (grid[i + 1] - grid[i])


def probabilities(tyg, creatinine):
    """Proporción de remuestreos en que estos valores caen en cada perfil."""
    d = _table()
    i, a = _position(d["tyg"], tyg)
    j, b = _position(d["creatinina"], creatinine)
    joint = d["F_conjunta"]
    ft = (1 - a) * d["F_tyg"][i] + a * d["F_tyg"][i + 1]
    fc = (1 - b) * d["F_creatinina"][j] + b * d["F_creatinina"][j + 1]
    both = ((1 - a) * (1 - b) * joint[i][j] + a * (1 - b) * joint[i + 1][j]
            + (1 - a) * b * joint[i][j + 1] + a * b * joint[i + 1][j + 1])
    values = {"muscular": ft - both, "metabolic": both, "nutrition": 1 - ft - fc + both, "reference": fc - both}
    return {key: min(max(value, 0.0), 1.0) for key, value in values.items()}


def stability(tyg, creatinine):
    return probabilities(tyg, creatinine)[classify(tyg, creatinine)]


def percent(value):
    """Redondeo a 5 %, acorde con la precisión de la tabla."""
    if value >= .975:
        return "más de 95 %"
    if value < .025:
        return "menos de 5 %"
    return f"cerca de {5 * round(value * 20)} %"


@lru_cache(maxsize=1)
def _background():
    width, height = 200, 160
    image = Image.new("RGB", (width, height))
    for px in range(width):
        x = X_RANGE[0] + (px + .5) / width * (X_RANGE[1] - X_RANGE[0])
        for py in range(height):
            y = Y_RANGE[1] - (py + .5) / height * (Y_RANGE[1] - Y_RANGE[0])
            doubt = min(1.0, (1 - stability(x, y)) / .5)
            image.putpixel((px, py), tuple(round(a + (b - a) * doubt) for a, b in zip((11, 38, 58), (245, 158, 66))))
    out = io.BytesIO()
    image.save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def map_image(points, label="Tus valores"):
    """Mapa en SVG. `points`: lista de (tyg, creatinina) en orden cronológico; se resalta la última."""
    left, top, w, h = 46, 16, 480, 300
    def xy(tyg, creatinine):
        fx = (min(max(tyg, X_RANGE[0]), X_RANGE[1]) - X_RANGE[0]) / (X_RANGE[1] - X_RANGE[0])
        fy = (min(max(creatinine, Y_RANGE[0]), Y_RANGE[1]) - Y_RANGE[0]) / (Y_RANGE[1] - Y_RANGE[0])
        return left + fx * w, top + h - fy * h
    cx, cy = xy(TYG_CUTOFF, CREATININE_CUTOFF)
    text = 'font-family="Arial,Helvetica,sans-serif"'
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 366"><style>@media (prefers-reduced-motion:reduce){{.pulse{{display:none}}}}</style>'
             '<rect width="540" height="366" rx="18" fill="#071A29"/>'
             f'<image href="{_background()}" x="{left}" y="{top}" width="{w}" height="{h}" preserveAspectRatio="none"/>'
             f'<g stroke="#9FE3EA" stroke-width="1.2" stroke-dasharray="6 5"><path d="M{cx:.1f} {top}V{top + h}M{left} {cy:.1f}H{left + w}"/></g>']
    for letter, x, y in (("D", left + 22, top + 32), ("C", left + w - 22, top + 32), ("B", left + 22, top + h - 14), ("A", left + w - 22, top + h - 14)):
        parts.append(f'<text x="{x}" y="{y}" {text} font-size="22" font-weight="700" fill="#E6F7F9" text-anchor="middle">{letter}</text>')
    for v in (7, 8, 9, 10, 11):
        parts.append(f'<text x="{xy(v, 0)[0]:.1f}" y="{top + h + 17}" {text} font-size="12" fill="#C6DCE4" text-anchor="middle">{v}</text>')
    for v in (0, 5, 10, 15, 20):
        parts.append(f'<text x="{left - 8}" y="{xy(7, v)[1] + 4:.1f}" {text} font-size="12" fill="#C6DCE4" text-anchor="end">{v}</text>')
    parts.append(f'<text x="{left + w / 2}" y="354" {text} font-size="13" fill="#E6F7F9" text-anchor="middle">Índice TyG</text>'
                 f'<text transform="translate(14 {top + h / 2}) rotate(-90)" {text} font-size="13" fill="#E6F7F9" text-anchor="middle">Creatinina (mg/dL)</text>')
    positions = [xy(*p) for p in points]
    if len(positions) > 1:
        parts.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in positions)}" fill="none" stroke="#7DF0F5" stroke-width="2"/>')
        parts += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#7DF0F5"/>' for x, y in positions[:-1]]
    x, y = positions[-1]
    parts.append(f'<circle class="pulse" cx="{x:.1f}" cy="{y:.1f}" r="9" fill="none" stroke="#7DF0F5" stroke-width="2"><animate attributeName="r" values="9;26" dur="1.8s" repeatCount="indefinite"/>'
                 '<animate attributeName="opacity" values="1;0" dur="1.8s" repeatCount="indefinite"/></circle>'
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="#FFFFFF" stroke="#0FB5BD" stroke-width="4"/></svg>')
    uri = "data:image/svg+xml;base64," + base64.b64encode("".join(parts).encode()).decode()
    tyg, creatinine = points[-1]
    alt = f"Mapa de estabilidad. {label}: TyG {tyg:.2f} y creatinina {creatinine:g} mg/dL, {STRATA[classify(tyg, creatinine)]['title']}."
    return f'<img class="st-map" src="{uri}" alt="{escape(alt)}">'


def stability_panel(tyg, creatinine):
    values = probabilities(tyg, creatinine)
    own = classify(tyg, creatinine)
    firm = values[own] >= FIRM
    heading = "Perfil firme" if firm else "Perfil en duda"
    message = ("Tus valores están lejos de los cortes: el perfil casi no cambia al repetir el análisis." if firm else
               "Tus valores están cerca de un corte: con otra muestra de pacientes, el perfil podría ser distinto.")
    bars = "".join(
        f'<div class="st-bar{" on" if key == own else ""}"><b>{STRATA[key]["symbol"]}</b><span><i style="width:{values[key] * 100:.0f}%"></i></span><em>{escape(percent(values[key]))}</em></div>'
        for key in sorted(values, key=lambda k: STRATA[k]["symbol"]))
    return (f'<div class="st-panel"><div class="st-side"><div class="st-eyebrow">ESTABILIDAD DEL PERFIL</div><h3>{heading}</h3>'
            f'<p>Se conserva en <strong>{escape(percent(values[own]))}</strong> de 10 000 repeticiones del análisis.</p><p>{message}</p>{bars}</div>'
            f'<div>{map_image([(tyg, creatinine)])}<small>Naranja: zona de duda. Líneas: cortes. Punto blanco: tus valores.</small></div></div>')
