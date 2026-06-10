from flask import Blueprint, request, jsonify

from services.ml_service import predict_academic_risk

ml_bp = Blueprint("ml", __name__)


@ml_bp.route("/api/predict", methods=["POST"])
def predict():
    data = request.get_json() or {}

    required_fields = [
        "promedio",
        "asistencia",
        "tareas_pendientes",
        "participacion",
    ]

    missing_fields = [field for field in required_fields if field not in data]

    if missing_fields:
        return jsonify({
            "success": False,
            "message": "Faltan campos obligatorios",
            "fields": missing_fields
        }), 400

    try:
        prediction = predict_academic_risk(data)
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Los valores enviados no son validos"
        }), 400

    return jsonify({
        "success": True,
        "prediction": prediction
    })
