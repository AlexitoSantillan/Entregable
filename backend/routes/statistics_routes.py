from pathlib import Path
import sqlite3

from flask import Blueprint, jsonify

from utils.auth import admin_required, staff_required


statistics_bp = Blueprint("statistics", __name__)
DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite"


def get_db():
    return sqlite3.connect(DB_PATH)


@statistics_bp.route("/api/statistics/dashboard", methods=["GET"])
@staff_required
def dashboard_statistics():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COALESCE(NULLIF(LOWER(riesgo), ''), 'sin_evaluar') AS riesgo,
               COUNT(*)
        FROM students
        GROUP BY COALESCE(NULLIF(LOWER(riesgo), ''), 'sin_evaluar')
    """)
    risk_distribution = [
        {"risk": row[0], "total": row[1]}
        for row in cursor.fetchall()
    ]

    cursor.execute("""
        SELECT strftime('%Y-%m', fecha) AS month,
               COUNT(*)
        FROM attendance
        GROUP BY strftime('%Y-%m', fecha)
        ORDER BY month
    """)
    monthly_attendance = [
        {"month": row[0], "total": row[1]}
        for row in cursor.fetchall()
    ]

    cursor.execute("""
        SELECT carrera,
               ROUND(AVG(promedio), 2)
        FROM students
        GROUP BY carrera
        ORDER BY carrera
    """)
    average_by_career = [
        {"career": row[0], "average": row[1] or 0}
        for row in cursor.fetchall()
    ]

    conn.close()

    return jsonify({
        "success": True,
        "risk_distribution": risk_distribution,
        "monthly_attendance": monthly_attendance,
        "average_by_career": average_by_career
    })


@statistics_bp.route("/api/admin/dashboard", methods=["GET"])
@admin_required
def admin_dashboard_metrics():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM users WHERE role='teacher'")
    total_teachers = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM attendance
        WHERE fecha = date('now', 'localtime')
    """)
    attendance_today = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM students
        WHERE LOWER(riesgo) = 'alto'
    """)
    high_risk_students = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "success": True,
        "total_students": total_students,
        "total_teachers": total_teachers,
        "attendance_today": attendance_today,
        "high_risk_students": high_risk_students
    })
