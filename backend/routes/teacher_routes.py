from flask import Blueprint, jsonify
import sqlite3

teacher_bp = Blueprint("teacher", __name__)

DB_PATH = "database/db.sqlite"


def get_db():
    return sqlite3.connect(DB_PATH)


@teacher_bp.route("/api/teacher/dashboard", methods=["GET"])
def teacher_dashboard():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "success": True,
        "total_students": total_students,
        "attendance_today": 0,
        "risk_high": 0
    })