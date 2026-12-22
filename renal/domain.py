"""Versioned research calculations. These strata are not diagnoses."""
from dataclasses import dataclass
from datetime import date
import math

# cohorte-1.0 usó 8.8 y 8.5; cohorte-2.0 usa las medianas de la muestra de referencia.
METHOD_VERSION = "cohorte-2.0"
TYG_CUTOFF = 9.06
CREATININE_CUTOFF = 8.76
COHORT_NOTE = (
    "Los cortes son las medianas de la muestra de referencia: 82 adultos en hemodiálisis de un hospital de "
    "Villahermosa, Tabasco (mayo a agosto de 2025). Son valores locales, sin validación externa."
)
SCOPE_NOTE = (
    "Estos datos por sí solos no permiten saber cuánta masa muscular tienes ni diagnosticar desnutrición. "
    "Revisa tus resultados con tu equipo de diálisis. No cambies tu alimentación ni tu tratamiento a partir de esta pantalla."
)
METHOD_NOTE = (
    "Herramienta académica que describe la posición del índice TyG y la creatinina prediálisis frente a dos cortes. "
    + COHORT_NOTE + " El perfil no es un diagnóstico, no expresa gravedad ni prioridad y no indica tratamiento. "
    "La validación externa está pendiente."
)

# --- Enlaces de divulgación (verificados en noviembre de 2026) ---------------------------
LINKS = {
    "insulina": ("Resistencia a la insulina y la prediabetes", "NIDDK · Institutos Nacionales de Salud",
                 "https://www.niddk.nih.gov/health-information/informacion-de-la-salud/diabetes/informacion-general/que-es/resistencia-insulina-prediabetes"),
    "trigliceridos": ("Triglicéridos: qué son y por qué importan", "MedlinePlus en español",
                      "https://medlineplus.gov/spanish/triglycerides.html"),
    "proteina": ("Cómo aumentar la ingesta de proteínas durante la diálisis", "National Kidney Foundation",
                 "https://www.kidney.org/es/temas-del-rinon/como-aumentar-la-ingesta-de-proteinas-durante-la-dialisis"),
    "alimentacion": ("Alimentación saludable durante la hemodiálisis", "NIDDK · Institutos Nacionales de Salud",
                     "https://www.niddk.nih.gov/health-information/informacion-de-la-salud/enfermedades-rinones/insuficiencia-renal/hemodialisis/alimentacion-saludable-durante"),
    "ejercicio": ("El ejercicio y la enfermedad del riñón crónica", "National Kidney Foundation",
                  "https://www.kidney.org/es/temas-del-rinon/el-ejercicio-y-la-enfermedad-del-rinon-cronica"),
    "corazon": ("Cómo mantener tu corazón sano durante la diálisis", "National Kidney Foundation",
                "https://www.kidney.org/es/temas-del-rinon/toma-medidas-para-mantener-tu-corazon-sano-durante-la-dialisis"),
    "dieta_hd": ("La hemodiálisis y tu dieta", "National Kidney Foundation",
                 "https://www.kidney.org/es/temas-del-rinon/la-hemodialisis-y-tu-dieta"),
}

# --- Cuatro perfiles descriptivos, sin orden de gravedad --------------------------------
# Las claves internas se conservan para poder abrir evaluaciones guardadas con versiones anteriores.
_COLOR, _BACKGROUND = "#1F78A8", "#E8F1F7"
STRATA = {
    "muscular": {
        "symbol": "A", "title": "Perfil A", "label": "TyG alto · creatinina baja", "color": _COLOR, "background": _BACKGROUND,
        "detail": "TyG igual o superior al corte y creatinina inferior al corte.",
    },
    "metabolic": {
        "symbol": "C", "title": "Perfil C", "label": "Ambos altos", "color": _COLOR, "background": _BACKGROUND,
        "detail": "TyG y creatinina iguales o superiores a sus cortes.",
    },
    "nutrition": {
        "symbol": "B", "title": "Perfil B", "label": "Ambos bajos", "color": _COLOR, "background": _BACKGROUND,
        "detail": "TyG y creatinina inferiores a sus cortes.",
    },
    "reference": {
        "symbol": "D", "title": "Perfil D", "label": "TyG bajo · creatinina alta", "color": _COLOR, "background": _BACKGROUND,
        "detail": "TyG inferior al corte y creatinina igual o superior al corte.",
    },
}
# Lecturas generales, iguales para todos los perfiles.
GENERAL_LINKS = ["dieta_hd", "trigliceridos", "ejercicio"]

@dataclass(frozen=True)
class Inputs:
    age: int
    glucose: float
    triglycerides: float
    creatinine: float
    weight: float
    height: float
    evaluated_on: str

    def validate(self):
        bounds = {
            "age": (1, 120, "Edad"), "glucose": (1, 1000, "Glucosa"),
            "triglycerides": (1, 3000, "Triglicéridos"), "creatinine": (.1, 50, "Creatinina"),
            "weight": (1, 400, "Peso"), "height": (50, 250, "Talla"),
        }
        for field, (low, high, label) in bounds.items():
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"{label}: ingresa un valor entre {low} y {high}.")
        if int(self.age) != self.age:
            raise ValueError("La edad debe expresarse en años enteros.")
        try:
            evaluation_date = date.fromisoformat(self.evaluated_on)
        except (TypeError, ValueError):
            raise ValueError("La fecha de evaluación no es válida.") from None
        if evaluation_date > date.today():
            raise ValueError("La fecha de evaluación no puede estar en el futuro.")

def classify(tyg, creatinine, tyg_cutoff=TYG_CUTOFF, creatinine_cutoff=CREATININE_CUTOFF):
    if not all(math.isfinite(v) for v in (tyg, creatinine, tyg_cutoff, creatinine_cutoff)):
        raise ValueError("Los indicadores deben ser números finitos.")
    if tyg >= tyg_cutoff:
        return "muscular" if creatinine < creatinine_cutoff else "metabolic"
    return "nutrition" if creatinine < creatinine_cutoff else "reference"

def calculate_tyg(glucose, triglycerides):
    """TyG only: no patient identity, kidney-specific cutoffs or persistence."""
    for value, high, label in ((glucose, 1000, "Glucosa"), (triglycerides, 3000, "Triglicéridos")):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 1 <= value <= high:
            raise ValueError(f"{label}: escribe el resultado de tu laboratorio, entre 1 y {high} mg/dL.")
    return math.log(triglycerides * glucose / 2)

def calculate(inputs):
    inputs.validate()
    tyg = calculate_tyg(inputs.glucose, inputs.triglycerides)
    return {
        "tyg": tyg, "bmi": inputs.weight / (inputs.height / 100) ** 2,
        "stratum": classify(tyg, inputs.creatinine), "method_version": METHOD_VERSION,
        "tyg_cutoff": TYG_CUTOFF, "creatinine_cutoff": CREATININE_CUTOFF,
    }

def precision_note(value, cutoff, decimals):
    if value < cutoff and round(value, decimals) >= cutoff:
        return f"Valor completo {value:.6f}; inferior al corte {cutoff}. La clasificación usa el valor sin redondear."
    return "La clasificación utiliza valores sin redondear."
