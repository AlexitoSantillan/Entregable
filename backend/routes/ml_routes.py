from flask import Blueprint, request, jsonify
import sqlite3
from pathlib import Path

from services.ml_service import predict_academic_risk
from utils.auth import staff_required

ml_bp = Blueprint("ml", __name__)
DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite"


def get_db():
    return sqlite3.connect(DB_PATH)


@ml_bp.route("/api/predict", methods=["POST"])
@staff_required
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


@ml_bp.route("/api/prediction/<int:student_id>", methods=["GET"])
@staff_required
def prediction_by_student(student_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, codigo, nombres, apellidos,
               promedio, asistencia, tareas, participacion
        FROM students
        WHERE id=?
    """, (student_id,))

    student = cursor.fetchone()
    conn.close()

    if student is None:
        return jsonify({
            "success": False,
            "message": "Estudiante no encontrado"
        }), 404

    prediction = predict_academic_risk({
        "promedio": student[4],
        "asistencia": student[5],
        "tareas_pendientes": student[6],
        "participacion": student[7],
    })

    return jsonify({
        "success": True,
        "student": {
            "id": student[0],
            "codigo": student[1],
            "nombres": student[2],
            "apellidos": student[3],
            "promedio": student[4],
            "asistencia": student[5],
            "tareas": student[6],
            "participacion": student[7],
        },
        "prediction": prediction
    })
