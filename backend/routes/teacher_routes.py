from flask import Blueprint, request, jsonify
import sqlite3
from pathlib import Path

from services.ml_service import predict_academic_risk
from utils.auth import teacher_required

teacher_bp = Blueprint("teacher", __name__)

DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite"


def get_db():
    return sqlite3.connect(DB_PATH)


@teacher_bp.route("/api/teacher/dashboard", methods=["GET"])
@teacher_required
def teacher_dashboard():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM attendance
        WHERE fecha = date('now', 'localtime')
    """)
    attendance_today = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM students
        WHERE riesgo = 'alto'
    """)
    risk_high = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "success": True,
        "total_students": total_students,
        "attendance_today": attendance_today,
        "risk_high": risk_high
    })


@teacher_bp.route("/api/teacher/students/<int:student_id>/academic", methods=["PUT"])
@teacher_required
def update_student_academic_data(student_id):
    data = request.get_json() or {}

    required_fields = ["promedio", "asistencia", "tareas", "participacion"]
    missing_fields = [field for field in required_fields if field not in data]

    if missing_fields:
        return jsonify({
            "success": False,
            "message": "Faltan campos academicos obligatorios",
            "fields": missing_fields
        }), 400

    try:
        promedio = float(data.get("promedio"))
        asistencia = float(data.get("asistencia"))
        tareas = int(data.get("tareas"))
        participacion = float(data.get("participacion"))
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Los valores academicos no son validos"
        }), 400

    if not (0 <= promedio <= 20 and 0 <= asistencia <= 100 and tareas >= 0 and 0 <= participacion <= 100):
        return jsonify({
            "success": False,
            "message": "Los valores academicos estan fuera de rango"
        }), 400

    prediction = predict_academic_risk({
        "promedio": promedio,
        "asistencia": asistencia,
        "tareas_pendientes": tareas,
        "participacion": participacion
    })

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE students
        SET promedio=?, asistencia=?, tareas=?, participacion=?, riesgo=?
        WHERE id=?
    """, (
        promedio,
        asistencia,
        tareas,
        participacion,
        prediction["risk"],
        student_id
    ))

    conn.commit()
    updated = cursor.rowcount
    conn.close()

    if updated == 0:
        return jsonify({
            "success": False,
            "message": "Estudiante no encontrado"
        }), 404

    return jsonify({
        "success": True,
        "message": "Datos academicos actualizados correctamente",
        "prediction": prediction,
        "student": {
            "id": student_id,
            "promedio": promedio,
            "asistencia": asistencia,
            "tareas": tareas,
            "participacion": participacion,
            "riesgo": prediction["risk"]
        }
    })
