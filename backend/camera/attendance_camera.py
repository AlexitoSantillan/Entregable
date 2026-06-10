import cv2
import sqlite3
import numpy as np
from pathlib import Path
from datetime import datetime, date
from camera.face_recognition import recognize_face

# ── RUTAS ─────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DB_PATH  = BASE_DIR.parent / "database" / "db.sqlite"


# ── CONEXIÓN BD ───────────────────────────────────────────
def get_conn():
    return sqlite3.connect(DB_PATH)


# ══════════════════════════════════════════════════════════
#  VERIFICAR SI YA SE REGISTRÓ ASISTENCIA HOY
# ══════════════════════════════════════════════════════════
def ya_asistio_hoy(student_id: int) -> bool:
    """
    Evita registrar dos veces al mismo estudiante
    en el mismo día.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    hoy = date.today().strftime("%Y-%m-%d")

    cursor.execute("""
        SELECT COUNT(*) FROM attendance
        WHERE  student_id = ?
        AND    fecha       = ?
    """, (student_id, hoy))

    count = cursor.fetchone()[0]
    conn.close()

    return count > 0


# ══════════════════════════════════════════════════════════
#  REGISTRAR ASISTENCIA EN BD
# ══════════════════════════════════════════════════════════
def registrar_asistencia(student_id: int) -> dict:
    """
    Inserta un registro de asistencia para hoy.
    Retorna dict con resultado.
    """
    if ya_asistio_hoy(student_id):
        return {
            "success":    False,
            "message":    "Asistencia ya registrada hoy",
            "duplicado":  True
        }

    conn   = get_conn()
    cursor = conn.cursor()

    ahora = datetime.now()

    cursor.execute("""
        INSERT INTO attendance (student_id, fecha, hora, estado)
        VALUES (?, ?, ?, ?)
    """, (
        student_id,
        ahora.strftime("%Y-%m-%d"),
        ahora.strftime("%H:%M:%S"),
        "presente"
    ))

    # Actualizar porcentaje de asistencia en tabla students
    # (cuenta asistencias / días transcurridos del ciclo * 100)
    cursor.execute("""
        UPDATE students
        SET    asistencia = ROUND(
                   (SELECT COUNT(*) FROM attendance
                    WHERE  student_id = ?) * 1.0
                   / MAX(
                       (SELECT COUNT(DISTINCT fecha) FROM attendance),
                       1
                     ) * 100,
               2)
        WHERE  id = ?
    """, (student_id, student_id))

    conn.commit()
    conn.close()

    return {
        "success":    True,
        "message":    "Asistencia registrada correctamente",
        "duplicado":  False,
        "hora":       ahora.strftime("%H:%M:%S"),
        "fecha":      ahora.strftime("%Y-%m-%d")
    }


# ══════════════════════════════════════════════════════════
#  STREAM CON RECONOCIMIENTO FACIAL
#  Genera frames MJPEG con nombre del estudiante dibujado
#  y registra asistencia automáticamente al reconocerlo
# ══════════════════════════════════════════════════════════
def gen_attendance_frames():
    """
    Generador de frames para Flask Response.
    Cada frame analiza si hay una cara conocida,
    dibuja el nombre y registra asistencia si corresponde.
    """
    cap = cv2.VideoCapture(0)

    # Detector de caras Haar (rápido, sin DeepFace en cada frame)
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    # Cache local: estudiantes ya reconocidos en esta sesión
    # para no llamar a DeepFace en cada frame (costoso)
    reconocidos   = {}   # { student_id: nombre_completo }
    frame_counter = 0
    ANALIZAR_CADA = 15   # analizar con DeepFace cada 15 frames

    ultimo_resultado = None  # último estudiante reconocido

    while True:
        ret, frame = cap.read()

        if not ret:
            break

        frame_counter += 1
        gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Detectar caras con Haar (rápido, en cada frame)
        caras = face_cascade.detectMultiScale(
            gris,
            scaleFactor  = 1.1,
            minNeighbors = 5,
            minSize      = (80, 80)
        )

        # Cada ANALIZAR_CADA frames → identificar con DeepFace
        if frame_counter % ANALIZAR_CADA == 0 and len(caras) > 0:
            resultado = recognize_face(frame)

            if resultado:
                sid = resultado["student_id"]

                # Registrar asistencia si aún no se hizo hoy
                if sid not in reconocidos:
                    reg = registrar_asistencia(sid)
                    reconocidos[sid] = (
                        f"{resultado['nombres']} {resultado['apellidos']}"
                    )
                    if reg["success"]:
                        print(
                            f"✅ Asistencia registrada: "
                            f"{reconocidos[sid]} — {reg['hora']}"
                        )

                ultimo_resultado = resultado
            else:
                ultimo_resultado = None

        # ── DIBUJAR EN FRAME ──────────────────────────────
        for (x, y, w, h) in caras:

            # Color del rectángulo según si fue reconocido
            if ultimo_resultado:
                color     = (0, 220, 100)   # verde → reconocido
                sid       = ultimo_resultado["student_id"]
                nombre    = reconocidos.get(
                    sid,
                    f"{ultimo_resultado['nombres']} "
                    f"{ultimo_resultado['apellidos']}"
                )
                ya_hoy    = ya_asistio_hoy(sid)
                sub_texto = "✓ Asistencia registrada" if ya_hoy else "Registrando..."
            else:
                color     = (0, 140, 255)   # naranja → detectado pero no identificado
                nombre    = "Identificando..."
                sub_texto = ""

            # Rectángulo alrededor de la cara
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)

            # Fondo negro semitransparente para el texto
            overlay = frame.copy()
            cv2.rectangle(
                overlay,
                (x, y - 52),
                (x + w, y),
                (0, 0, 0),
                -1
            )
            cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

            # Nombre del estudiante
            cv2.putText(
                frame, nombre,
                (x + 6, y - 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55, (255, 255, 255), 1, cv2.LINE_AA
            )

            # Sub-texto (estado asistencia)
            if sub_texto:
                cv2.putText(
                    frame, sub_texto,
                    (x + 6, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.42, color, 1, cv2.LINE_AA
                )

        # Timestamp en esquina superior izquierda
        ahora_str = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
        cv2.putText(
            frame, ahora_str,
            (10, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5, (200, 200, 200), 1, cv2.LINE_AA
        )

        # Contador de reconocidos en sesión
        cv2.putText(
            frame,
            f"Registrados hoy: {len(reconocidos)}",
            (10, 48),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5, (100, 220, 100), 1, cv2.LINE_AA
        )

        # Codificar frame a JPEG
        ret2, buffer = cv2.imencode(".jpg", frame)
        if not ret2:
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + buffer.tobytes()
            + b"\r\n"
        )

    cap.release()


# ══════════════════════════════════════════════════════════
#  OBTENER ASISTENCIAS DEL DÍA
# ══════════════════════════════════════════════════════════
def get_asistencias_hoy() -> list:
    """
    Retorna lista de asistencias registradas hoy
    con nombre del estudiante incluido.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    hoy = date.today().strftime("%Y-%m-%d")

    cursor.execute("""
        SELECT a.id,
               a.student_id,
               s.nombres,
               s.apellidos,
               s.carrera,
               a.hora,
               a.estado
        FROM   attendance a
        JOIN   students   s ON s.id = a.student_id
        WHERE  a.fecha = ?
        ORDER  BY a.hora DESC
    """, (hoy,))

    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "id":         row[0],
            "student_id": row[1],
            "nombres":    row[2],
            "apellidos":  row[3],
            "carrera":    row[4],
            "hora":       row[5],
            "estado":     row[6]
        }
        for row in rows
    ]


# ══════════════════════════════════════════════════════════
#  OBTENER HISTORIAL DE ASISTENCIAS DE UN ESTUDIANTE
# ══════════════════════════════════════════════════════════
def get_historial_estudiante(student_id: int) -> list:
    """
    Retorna todas las asistencias de un estudiante
    ordenadas por fecha descendente.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT fecha, hora, estado
        FROM   attendance
        WHERE  student_id = ?
        ORDER  BY fecha DESC, hora DESC
    """, (student_id,))

    rows = cursor.fetchall()
    conn.close()

    return [
        {"fecha": row[0], "hora": row[1], "estado": row[2]}
        for row in rows
    ]
