from flask import Blueprint, request, jsonify
import sqlite3
import cv2
import base64
import numpy as np
from pathlib import Path
from camera.face_recognition import recognize_face_user
from utils.auth import (
    create_token,
    hash_password,
    is_password_hash,
    migrate_plain_password,
    verify_password
)

auth_bp = Blueprint("auth", __name__)
DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite"

def get_db():
    return sqlite3.connect(DB_PATH)


# ── LOGIN CON CONTRASEÑA ──────────────────────────────────
@auth_bp.route("/api/login", methods=["POST"])
def login():
    data     = request.get_json() or {}
    email    = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "success": False,
            "message": "Email y password son obligatorios"
        }), 400

    conn   = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, email, password, role
        FROM users
        WHERE email=?
    """, (email,))

    user = cursor.fetchone()
    conn.close()

    if not user or not verify_password(user[3], password):
        return jsonify({"success": False, "message": "Credenciales incorrectas"})

    if not is_password_hash(user[3]):
        migrate_plain_password(user[0], password)

    user_data = {
        "id": user[0],
        "name": user[1],
        "email": user[2],
        "role": user[4]
    }

    redirects = {
        "admin":   "/admin.html",
        "teacher": "/teacher.html",
        "student": "/student.html"
    }

    return jsonify({
        "success": True,
        "user": user_data,
        "token": create_token(user_data),
        "redirect": redirects.get(user_data["role"], "/")
    })


# ── LOGIN CON RECONOCIMIENTO FACIAL ──────────────────────
@auth_bp.route("/api/login/face", methods=["POST"])
def login_face():
    data      = request.get_json() or {}
    image_b64 = data.get("image")

    if not image_b64:
        return jsonify({"success": False, "message": "No se recibió imagen"}), 400

    try:
        img_bytes = base64.b64decode(image_b64)
        np_arr    = np.frombuffer(img_bytes, np.uint8)
        frame     = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    except Exception:
        return jsonify({"success": False, "message": "Imagen inválida"}), 400

    if frame is None:
        return jsonify({"success": False, "message": "No se pudo procesar la imagen"}), 400

    user = recognize_face_user(frame)

    if not user:
        return jsonify({"success": False, "message": "Rostro no reconocido"}), 401

    redirects = {
        "admin":   "/admin.html",
        "teacher": "/teacher.html"
    }

    return jsonify({
        "success":  True,
        "message":  f"Bienvenido, {user['name']}",
        "user": {
            "id":    user["user_id"],
            "name":  user["name"],
            "email": user["email"],
            "role":  user["role"]
        },
        "token": create_token({
            "id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"]
        }),
        "redirect": redirects.get(user["role"], "/")
    })
