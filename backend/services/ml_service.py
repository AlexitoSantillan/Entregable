from pathlib import Path

import joblib
import numpy as np


MODEL_PATH = Path(__file__).resolve().parents[2] / "ml_training" / "model.pkl"
MODEL = None
MODEL_LOAD_ERROR = None


def load_model():
    global MODEL, MODEL_LOAD_ERROR

    if MODEL is not None or MODEL_LOAD_ERROR is not None:
        return MODEL

    if not MODEL_PATH.exists() or MODEL_PATH.stat().st_size == 0:
        MODEL_LOAD_ERROR = "Modelo no disponible o vacio"
        return None

    try:
        MODEL = joblib.load(MODEL_PATH)
    except Exception as exc:
        MODEL_LOAD_ERROR = str(exc)
        MODEL = None

    return MODEL


def normalize_risk(value):
    risk = str(value).strip().lower()

    if risk in ("0", "bajo", "low"):
        return "bajo"
    if risk in ("1", "medio", "medium"):
        return "medio"
    if risk in ("2", "alto", "high"):
        return "alto"

    return risk or "sin_evaluar"


def heuristic_prediction(data):
    promedio = float(data.get("promedio", 0))
    asistencia = float(data.get("asistencia", 0))
    tareas_pendientes = int(data.get("tareas_pendientes", 0))
    participacion = float(data.get("participacion", 0))

    score = 0

    if promedio < 11:
        score += 40
    elif promedio < 14:
        score += 20

    if asistencia < 70:
        score += 35
    elif asistencia < 85:
        score += 15

    if tareas_pendientes >= 5:
        score += 20
    elif tareas_pendientes >= 2:
        score += 10

    if participacion < 40:
        score += 15
    elif participacion < 70:
        score += 5

    score = min(score, 100)

    if score >= 70:
        risk = "alto"
        recommendation = "Intervencion academica inmediata"
    elif score >= 40:
        risk = "medio"
        recommendation = "Seguimiento semanal y refuerzo academico"
    else:
        risk = "bajo"
        recommendation = "Mantener monitoreo regular"

    return {
        "risk": risk,
        "score": score,
        "confidence": None,
        "recommendation": recommendation,
        "source": "heuristic"
    }


def recommendation_for(risk):
    if risk == "alto":
        return "Intervencion academica inmediata"
    if risk == "medio":
        return "Seguimiento semanal y refuerzo academico"
    return "Mantener monitoreo regular"


def predict_academic_risk(data):
    features = np.array([[
        float(data.get("promedio", 0)),
        float(data.get("asistencia", 0)),
        int(data.get("tareas_pendientes", 0)),
        float(data.get("participacion", 0)),
    ]])

    model = load_model()

    if model is None:
        prediction = heuristic_prediction(data)
        prediction["model_error"] = MODEL_LOAD_ERROR
        return prediction

    predicted_value = model.predict(features)[0]
    risk = normalize_risk(predicted_value)
    confidence = None

    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(features)[0]
        confidence = round(float(max(probabilities)) * 100, 2)

    return {
        "risk": risk,
        "score": confidence if confidence is not None else 0,
        "confidence": confidence,
        "recommendation": recommendation_for(risk),
        "source": "model"
    }
