import sqlite3
from pathlib import Path
from datetime import date

from camera.face_recognition  import register_face, delete_face, has_face
from camera.attendance_camera import (
    get_asistencias_hoy,
    get_historial_estudiante,
    registrar_asistencia
)

# ── RUTAS ─────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DB_PATH  = BASE_DIR.parent / "database" / "db.sqlite"


def get_conn():
    return sqlite3.connect(DB_PATH)


# ══════════════════════════════════════════════════════════
#  SERVICIO: REGISTRO FACIAL
# ══════════════════════════════════════════════════════════
def service_register_face(student_id: int, num_fotos: int = 5) -> dict:
    """
    Verifica que el estudiante exista antes de registrar su cara.
    Retorna resultado del proceso.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, nombres, apellidos FROM students WHERE id = ?",
        (student_id,)
    )
    student = cursor.fetchone()
    conn.close()

    if not student:
        return {
            "success": False,
            "message": f"No existe un estudiante con ID {student_id}"
        }

    # Verificar si ya tiene cara registrada
    if has_face(student_id):
        return {
            "success": False,
            "message": f"{student[1]} {student[2]} ya tiene cara registrada. "
                       f"Elimínala primero si deseas volver a registrar."
        }

    return register_face(student_id, num_fotos)


# ══════════════════════════════════════════════════════════
#  SERVICIO: ELIMINAR CARA
# ══════════════════════════════════════════════════════════
def service_delete_face(student_id: int) -> dict:
    """Elimina encodings y fotos de un estudiante."""
    if not has_face(student_id):
        return {
            "success": False,
            "message": "Este estudiante no tiene cara registrada"
        }

    return delete_face(student_id)


# ══════════════════════════════════════════════════════════
#  SERVICIO: ESTADO FACIAL DE TODOS LOS ESTUDIANTES
# ══════════════════════════════════════════════════════════
def service_face_status() -> dict:
    """
    Retorna lista de todos los estudiantes indicando
    si tienen o no cara registrada.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT s.id, s.nombres, s.apellidos, s.carrera, s.ciclo,
               COUNT(fe.id) as tiene_cara
        FROM   students s
        LEFT JOIN face_encodings fe ON fe.student_id = s.id
        GROUP  BY s.id
        ORDER  BY s.apellidos
    """)

    rows = cursor.fetchall()
    conn.close()

    return {
        "success":    True,
        "estudiantes": [
            {
                "id":        row[0],
                "nombres":   row[1],
                "apellidos": row[2],
                "carrera":   row[3],
                "ciclo":     row[4],
                "tiene_cara": row[5] > 0
            }
            for row in rows
        ]
    }


# ══════════════════════════════════════════════════════════
#  SERVICIO: RESUMEN DE ASISTENCIA DEL DÍA
# ══════════════════════════════════════════════════════════
def service_resumen_hoy() -> dict:
    """
    Retorna asistencias de hoy + estadísticas rápidas:
    total presentes, total estudiantes, porcentaje.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    # Total de estudiantes registrados
    cursor.execute("SELECT COUNT(*) FROM students")
    total_estudiantes = cursor.fetchone()[0]
    conn.close()

    asistencias = get_asistencias_hoy()
    presentes   = len(asistencias)

    porcentaje = round(
        (presentes / total_estudiantes * 100)
        if total_estudiantes > 0 else 0,
        1
    )

    return {
        "success":           True,
        "fecha":             date.today().strftime("%Y-%m-%d"),
        "presentes":         presentes,
        "total_estudiantes": total_estudiantes,
        "porcentaje":        porcentaje,
        "asistencias":       asistencias
    }


# ══════════════════════════════════════════════════════════
#  SERVICIO: HISTORIAL DE ESTUDIANTE
# ══════════════════════════════════════════════════════════
def service_historial(student_id: int) -> dict:
    """
    Retorna historial de asistencia de un estudiante
    con su información básica incluida.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT nombres, apellidos, carrera, asistencia FROM students WHERE id = ?",
        (student_id,)
    )
    student = cursor.fetchone()
    conn.close()

    if not student:
        return {
            "success": False,
            "message": f"No existe un estudiante con ID {student_id}"
        }

    historial = get_historial_estudiante(student_id)

    return {
        "success":    True,
        "student_id": student_id,
        "nombres":    student[0],
        "apellidos":  student[1],
        "carrera":    student[2],
        "asistencia": student[3],
        "historial":  historial,
        "total":      len(historial)
    }


# ══════════════════════════════════════════════════════════
#  SERVICIO: REGISTRAR ASISTENCIA MANUAL
#  (para casos donde el docente quiere registrar sin cámara)
# ══════════════════════════════════════════════════════════
def service_registrar_manual(student_id: int) -> dict:
    """
    Registra asistencia de forma manual sin usar la cámara.
    Útil como respaldo cuando falla el reconocimiento facial.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM students WHERE id = ?",
        (student_id,)
    )
    existe = cursor.fetchone()
    conn.close()

    if not existe:
        return {
            "success": False,
            "message": f"No existe un estudiante con ID {student_id}"
        }

    return registrar_asistencia(student_id)
