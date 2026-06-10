import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite"


def get_db():
    return sqlite3.connect(DB_PATH)


def login_with_password(email: str, password: str):
    """
    Valida credenciales y devuelve el usuario o None.
    """
    conn   = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, email, role
        FROM users
        WHERE email=? AND password=?
    """, (email, password))

    user = cursor.fetchone()
    conn.close()

    if not user:
        return None

    return {
        "id":    user[0],
        "name":  user[1],
        "email": user[2],
        "role":  user[3]
    }


def get_user_by_id(user_id: int):
    """
    Devuelve un usuario por su ID o None si no existe.
    """
    conn   = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, email, role
        FROM users WHERE id=?
    """, (user_id,))

    user = cursor.fetchone()
    conn.close()

    if not user:
        return None

    return {
        "id":    user[0],
        "name":  user[1],
        "email": user[2],
        "role":  user[3]
    }


def get_redirect(role: str) -> str:
    redirects = {
        "admin":   "/admin.html",
        "teacher": "/teacher.html",
        "student": "/student.html"
    }
    return redirects.get(role, "/")