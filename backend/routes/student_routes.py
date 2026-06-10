from flask import Blueprint, request, jsonify
import sqlite3
from utils.auth import admin_required, staff_required

student_bp = Blueprint("student", __name__)


def get_db():
    return sqlite3.connect("database/db.sqlite")


def student_to_dict(student):
    return {
        "id": student[0],
        "codigo": student[1],
        "nombres": student[2],
        "apellidos": student[3],
        "carrera": student[4],
        "ciclo": student[5],
        "promedio": student[6],
        "asistencia": student[7],
        "tareas": student[8],
        "participacion": student[9],
        "riesgo": student[10],
    }


@student_bp.route("/api/students", methods=["GET"])
@staff_required
def get_students():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, codigo, nombres, apellidos, carrera, ciclo,
               promedio, asistencia, tareas, participacion, riesgo
        FROM students
        ORDER BY id DESC
    """)

    students = [student_to_dict(student) for student in cursor.fetchall()]
    conn.close()

    return jsonify({
        "success": True,
        "students": students
    })


@student_bp.route("/api/students/<int:student_id>", methods=["GET"])
@staff_required
def get_student(student_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, codigo, nombres, apellidos, carrera, ciclo,
               promedio, asistencia, tareas, participacion, riesgo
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

    return jsonify({
        "success": True,
        "student": student_to_dict(student)
    })


@student_bp.route("/api/students", methods=["POST"])
@admin_required
def create_student():
    data = request.get_json() or {}
    codigo = data.get("codigo")
    nombres = data.get("nombres")
    apellidos = data.get("apellidos")
    carrera = data.get("carrera")
    ciclo = data.get("ciclo")

    if not codigo or not nombres or not apellidos or not carrera or ciclo is None:
        return jsonify({
            "success": False,
            "message": "codigo, nombres, apellidos, carrera y ciclo son obligatorios"
        }), 400

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO students (codigo, nombres, apellidos, carrera, ciclo)
        VALUES (?, ?, ?, ?, ?)
    """, (codigo, nombres, apellidos, carrera, ciclo))

    conn.commit()
    student_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "success": True,
        "message": "Estudiante creado correctamente",
        "student": {
            "id": student_id,
            "codigo": codigo,
            "nombres": nombres,
            "apellidos": apellidos,
            "carrera": carrera,
            "ciclo": ciclo
        }
    }), 201


@student_bp.route("/api/students/<int:student_id>", methods=["PUT"])
@admin_required
def update_student(student_id):
    data = request.get_json() or {}
    codigo = data.get("codigo")
    nombres = data.get("nombres")
    apellidos = data.get("apellidos")
    carrera = data.get("carrera")
    ciclo = data.get("ciclo")

    if not codigo or not nombres or not apellidos or not carrera or ciclo is None:
        return jsonify({
            "success": False,
            "message": "codigo, nombres, apellidos, carrera y ciclo son obligatorios"
        }), 400

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE students
        SET codigo=?, nombres=?, apellidos=?, carrera=?, ciclo=?
        WHERE id=?
    """, (codigo, nombres, apellidos, carrera, ciclo, student_id))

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
        "message": "Estudiante actualizado correctamente",
        "student": {
            "id": student_id,
            "codigo": codigo,
            "nombres": nombres,
            "apellidos": apellidos,
            "carrera": carrera,
            "ciclo": ciclo
        }
    })


@student_bp.route("/api/students/<int:student_id>", methods=["DELETE"])
@admin_required
def delete_student(student_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM students
        WHERE id=?
    """, (student_id,))

    conn.commit()
    deleted = cursor.rowcount
    conn.close()

    if deleted == 0:
        return jsonify({
            "success": False,
            "message": "Estudiante no encontrado"
        }), 404

    return jsonify({
        "success": True,
        "message": "Estudiante eliminado correctamente"
    })
