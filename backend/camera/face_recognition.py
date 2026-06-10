import cv2
import numpy as np
import sqlite3
import pickle
from pathlib import Path
from datetime import datetime
from deepface import DeepFace

# ── RUTAS ─────────────────────────────────────────────────
BASE_DIR     = Path(__file__).resolve().parent
DB_PATH      = BASE_DIR.parent / "database" / "db.sqlite"
DATASET_DIR  = BASE_DIR / "dataset_faces"

# Crear carpeta dataset si no existe
DATASET_DIR.mkdir(exist_ok=True)


# ── CONEXIÓN BD ───────────────────────────────────────────
def get_conn():
    return sqlite3.connect(DB_PATH)


# ══════════════════════════════════════════════════════════
#  REGISTRAR CARA DE UN ESTUDIANTE
#  Captura N fotos desde la cámara, extrae el embedding
#  con DeepFace y lo guarda en face_encodings
# ══════════════════════════════════════════════════════════
def register_face(student_id: int, num_fotos: int = 5):
    """
    Abre la cámara, captura `num_fotos` del estudiante,
    extrae el embedding facial y lo guarda en la BD.

    Retorna: dict { success, message, fotos_guardadas }
    """
    conn   = get_conn()
    cursor = conn.cursor()

    # Verificar que el estudiante existe
    cursor.execute(
        "SELECT nombres, apellidos FROM students WHERE id = ?",
        (student_id,)
    )
    student = cursor.fetchone()

    if not student:
        conn.close()
        return {"success": False, "message": "Estudiante no encontrado"}

    nombres   = student[0]
    apellidos = student[1]

    # Carpeta individual del estudiante
    student_dir = DATASET_DIR / f"student_{student_id}"
    student_dir.mkdir(exist_ok=True)

    cap          = cv2.VideoCapture(0)
    fotos_ok     = 0
    intentos     = 0
    MAX_INTENTOS = 30  # máx frames antes de rendirse

    print(f"📷 Registrando cara de: {nombres} {apellidos}")
    print(f"   Capturando {num_fotos} fotos...")

    while fotos_ok < num_fotos and intentos < MAX_INTENTOS:

        ret, frame = cap.read()
        intentos  += 1

        if not ret:
            continue

        foto_path = str(student_dir / f"foto_{fotos_ok}.jpg")

        try:
            # Verificar que hay una cara en el frame
            faces = DeepFace.extract_faces(
                img_path      = frame,
                detector_backend = "opencv",
                enforce_detection = True
            )

            if faces:
                cv2.imwrite(foto_path, frame)

                # Extraer embedding (vector numérico de la cara)
                result = DeepFace.represent(
                    img_path         = frame,
                    model_name       = "Facenet",
                    detector_backend = "opencv",
                    enforce_detection = True
                )

                embedding = result[0]["embedding"]

                # Guardar embedding como BLOB en BD
                cursor.execute("""
                    INSERT INTO face_encodings
                        (student_id, encoding, fecha_registro)
                    VALUES (?, ?, ?)
                """, (
                    student_id,
                    pickle.dumps(np.array(embedding)),
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ))

                conn.commit()
                fotos_ok += 1
                print(f"   ✅ Foto {fotos_ok}/{num_fotos} registrada")

        except Exception:
            # No se detectó cara en este frame, seguir intentando
            pass

    cap.release()
    conn.close()

    if fotos_ok == 0:
        return {
            "success": False,
            "message": "No se detectó ninguna cara. Asegúrate de estar frente a la cámara."
        }

    return {
        "success":        True,
        "message":        f"Cara registrada correctamente ({fotos_ok} fotos)",
        "fotos_guardadas": fotos_ok
    }


# ══════════════════════════════════════════════════════════
#  RECONOCER CARA EN UN FRAME
#  Dado un frame de cámara, compara con todos los encodings
#  guardados y retorna el estudiante más similar
# ══════════════════════════════════════════════════════════
def recognize_face(frame):
    """
    Recibe un frame de OpenCV (numpy array),
    compara con los encodings de la BD y retorna
    el estudiante identificado o None.

    Retorna: dict { student_id, nombres, apellidos, distancia }
             o None si no se reconoce a nadie
    """
    conn   = get_conn()
    cursor = conn.cursor()

    try:
        # Extraer embedding del frame actual
        result = DeepFace.represent(
            img_path          = frame,
            model_name        = "Facenet",
            detector_backend  = "opencv",
            enforce_detection = True
        )

        if not result:
            conn.close()
            return None

        embedding_actual = np.array(result[0]["embedding"])

    except Exception:
        conn.close()
        return None

    # Cargar todos los encodings de la BD
    cursor.execute("""
        SELECT fe.student_id, fe.encoding,
               s.nombres, s.apellidos
        FROM   face_encodings fe
        JOIN   students s ON s.id = fe.student_id
    """)

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return None

    mejor_match    = None
    menor_distancia = float("inf")
    UMBRAL          = 0.6  # distancia máxima para considerar match

    for row in rows:
        student_id = row[0]
        encoding   = pickle.loads(row[1])
        nombres    = row[2]
        apellidos  = row[3]

        # Distancia euclidiana entre embeddings
        distancia = np.linalg.norm(embedding_actual - encoding)

        if distancia < menor_distancia:
            menor_distancia = distancia
            mejor_match = {
                "student_id": student_id,
                "nombres":    nombres,
                "apellidos":  apellidos,
                "distancia":  round(float(distancia), 4)
            }

    if mejor_match and menor_distancia < UMBRAL:
        return mejor_match

    return None  # nadie reconocido


# ══════════════════════════════════════════════════════════
#  ELIMINAR ENCODINGS DE UN ESTUDIANTE
# ══════════════════════════════════════════════════════════
def delete_face(student_id: int):
    """Elimina todos los encodings faciales de un estudiante."""
    conn   = get_conn()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM face_encodings WHERE student_id = ?",
        (student_id,)
    )
    conn.commit()
    conn.close()

    # Eliminar también las fotos del dataset
    import shutil
    student_dir = DATASET_DIR / f"student_{student_id}"
    if student_dir.exists():
        shutil.rmtree(student_dir)

    return {"success": True, "message": "Encodings eliminados"}


# ══════════════════════════════════════════════════════════
#  VERIFICAR SI UN ESTUDIANTE TIENE CARA REGISTRADA
# ══════════════════════════════════════════════════════════
def has_face(student_id: int) -> bool:
    conn   = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM face_encodings WHERE student_id = ?",
        (student_id,)
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0