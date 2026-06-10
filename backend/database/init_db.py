import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

# Conexión a la base de datos
DB_PATH = Path(__file__).resolve().parent / "db.sqlite"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# ── USUARIOS ──────────────────────────────────────────────
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT    NOT NULL,
    email    TEXT    UNIQUE NOT NULL,
    password TEXT    NOT NULL,
    role     TEXT    NOT NULL
)
""")

# Usuario administrador de prueba
cursor.execute("""
INSERT OR IGNORE INTO users (name, email, password, role)
VALUES (?, ?, ?, ?)
""", ('Admin', 'admin@gmail.com', generate_password_hash('1234'), 'admin'))

# ── ESTUDIANTES ───────────────────────────────────────────
cursor.execute("""
CREATE TABLE IF NOT EXISTS students (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo         TEXT    NOT NULL,
    nombres        TEXT    NOT NULL,
    apellidos      TEXT    NOT NULL,
    carrera        TEXT    NOT NULL,
    ciclo          INTEGER NOT NULL,
    promedio       REAL    DEFAULT 0,
    asistencia     REAL    DEFAULT 0,
    tareas         REAL    DEFAULT 0,
    participacion  REAL    DEFAULT 0,
    riesgo         TEXT    DEFAULT 'SIN_EVALUAR'
)
""")

# ── ENCODINGS FACIALES ────────────────────────────────────
# Guarda la "huella facial" de cada estudiante como BLOB
cursor.execute("""
CREATE TABLE IF NOT EXISTS face_encodings (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id       INTEGER NOT NULL,
    encoding         BLOB    NOT NULL,
    fecha_registro   TEXT    NOT NULL,
    FOREIGN KEY (student_id) REFERENCES students(id)
)
""")

# ── ASISTENCIA ────────────────────────────────────────────
cursor.execute("""
CREATE TABLE IF NOT EXISTS attendance (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    fecha      TEXT    NOT NULL,
    hora       TEXT    NOT NULL,
    estado     TEXT    DEFAULT 'presente',
    FOREIGN KEY (student_id) REFERENCES students(id)
)
""")

# ── ENCODINGS FACIALES DE USUARIOS (admin/teacher) ───────
cursor.execute("""
CREATE TABLE IF NOT EXISTS user_face_encodings (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL,
    encoding       BLOB    NOT NULL,
    fecha_registro TEXT    NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")
conn.commit()
print("   → Tabla: user_face_encodings")

# Guardar cambios
conn.commit()
conn.close()

print("✅ Base de datos creada correctamente")
print("   → Tabla: users")
print("   → Tabla: students")
print("   → Tabla: face_encodings")
print("   → Tabla: attendance")
