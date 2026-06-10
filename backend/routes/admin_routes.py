from flask import Blueprint, request, jsonify
import sqlite3
from pathlib import Path

admin_bp = Blueprint("admin", __name__)
DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite"


def get_db():
    return sqlite3.connect(DB_PATH)


def user_to_dict(user):
    return {
        "id": user[0],
        "name": user[1],
        "email": user[2],
        "role": user[3],
    }


@admin_bp.route("/api/users", methods=["GET"])
def get_users():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, email, role
        FROM users
        ORDER BY id DESC
    """)

    users = [user_to_dict(user) for user in cursor.fetchall()]
    conn.close()

    return jsonify({
        "success": True,
        "users": users
    })


@admin_bp.route("/api/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, email, role
        FROM users
        WHERE id=?
    """, (user_id,))

    user = cursor.fetchone()
    conn.close()

    if user is None:
        return jsonify({
            "success": False,
            "message": "Usuario no encontrado"
        }), 404

    return jsonify({
        "success": True,
        "user": user_to_dict(user)
    })


@admin_bp.route("/api/users", methods=["POST"])
def create_user():
    data = request.get_json() or {}
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")

    if not name or not email or not password or not role:
        return jsonify({
            "success": False,
            "message": "name, email, password y role son obligatorios"
        }), 400

    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO users (name, email, password, role)
            VALUES (?, ?, ?, ?)
        """, (name, email, password, role))

        conn.commit()
        user_id = cursor.lastrowid
        conn.close()

        return jsonify({
            "success": True,
            "message": "Usuario creado correctamente",
            "user": {
                "id": user_id,
                "name": name,
                "email": email,
                "role": role
            }
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({
            "success": False,
            "message": "El email ya existe"
        }), 409


@admin_bp.route("/api/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    data = request.get_json() or {}
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")

    if not name or not email or not role:
        return jsonify({
            "success": False,
            "message": "name, email y role son obligatorios"
        }), 400

    try:
        conn = get_db()
        cursor = conn.cursor()

        if password:
            cursor.execute("""
                UPDATE users
                SET name=?, email=?, password=?, role=?
                WHERE id=?
            """, (name, email, password, role, user_id))
        else:
            cursor.execute("""
                UPDATE users
                SET name=?, email=?, role=?
                WHERE id=?
            """, (name, email, role, user_id))

        conn.commit()
        updated = cursor.rowcount
        conn.close()

        if updated == 0:
            return jsonify({
                "success": False,
                "message": "Usuario no encontrado"
            }), 404

        return jsonify({
            "success": True,
            "message": "Usuario actualizado correctamente",
            "user": {
                "id": user_id,
                "name": name,
                "email": email,
                "role": role
            }
        })

    except sqlite3.IntegrityError:
        return jsonify({
            "success": False,
            "message": "El email ya existe"
        }), 409


@admin_bp.route("/api/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM users
        WHERE id=?
    """, (user_id,))

    conn.commit()
    deleted = cursor.rowcount
    conn.close()

    if deleted == 0:
        return jsonify({
            "success": False,
            "message": "Usuario no encontrado"
        }), 404

    return jsonify({
        "success": True,
        "message": "Usuario eliminado correctamente"
    })
