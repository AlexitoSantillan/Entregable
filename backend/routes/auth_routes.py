from flask import Blueprint, request, jsonify
import sqlite3
from pathlib import Path

auth_bp = Blueprint("auth", __name__)
DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite"

def get_db():
    return sqlite3.connect(DB_PATH)


@auth_bp.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "success": False,
            "message": "Email y password son obligatorios"
        }), 400

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, email, role
        FROM users
        WHERE email=? AND password=?
    """, (email, password))

    user = cursor.fetchone()
    conn.close()

    if user:
        return jsonify({
            "success": True,
            "user": {
                "id": user[0],
                "name": user[1],
                "email": user[2],
                "role": user[3]
            }
        })

    return jsonify({"success": False, "message": "Credenciales incorrectas"})
