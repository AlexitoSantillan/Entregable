from functools import wraps
from pathlib import Path
import sqlite3

from flask import current_app, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash


DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite"
TOKEN_MAX_AGE = 60 * 60 * 8


def get_db():
    return sqlite3.connect(DB_PATH)


def is_password_hash(password: str) -> bool:
    return isinstance(password, str) and (
        password.startswith("scrypt:")
        or password.startswith("pbkdf2:")
    )


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(stored_password: str, plain_password: str) -> bool:
    if is_password_hash(stored_password):
        return check_password_hash(stored_password, plain_password)
    return stored_password == plain_password


def migrate_plain_password(user_id: int, plain_password: str) -> None:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET password=? WHERE id=?",
        (hash_password(plain_password), user_id)
    )
    conn.commit()
    conn.close()


def create_token(user: dict) -> str:
    serializer = URLSafeTimedSerializer(current_app.secret_key)
    return serializer.dumps({
        "id": user["id"],
        "role": user["role"],
        "email": user["email"]
    }, salt="auth-token")


def get_current_user():
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split(" ", 1)[1].strip()
    serializer = URLSafeTimedSerializer(current_app.secret_key)

    try:
        payload = serializer.loads(
            token,
            salt="auth-token",
            max_age=TOKEN_MAX_AGE
        )
    except (BadSignature, SignatureExpired):
        return None

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, email, role FROM users WHERE id=?",
        (payload.get("id"),)
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "id": row[0],
        "name": row[1],
        "email": row[2],
        "role": row[3]
    }


def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = get_current_user()

            if not user:
                return jsonify({
                    "success": False,
                    "message": "Token de autenticacion requerido"
                }), 401

            if user["role"] not in allowed_roles:
                return jsonify({
                    "success": False,
                    "message": "No tienes permiso para realizar esta accion"
                }), 403

            return fn(*args, **kwargs)

        return wrapper

    return decorator


admin_required = role_required("admin")
teacher_required = role_required("teacher")
staff_required = role_required("admin", "teacher")
