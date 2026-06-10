import cv2
import numpy as np
import sqlite3
import pickle
import time
from pathlib import Path
from datetime import datetime
from deepface import DeepFace

# ── RUTAS ─────────────────────────────────────────────────
BASE_DIR    = Path(__file__).resolve().parent
DB_PATH     = BASE_DIR.parent / "database" / "db.sqlite"
DATASET_DIR = BASE_DIR / "dataset_faces"
DATASET_DIR.mkdir(exist_ok=True)

# ── FaceNet: umbral correcto para distancia euclidiana ────
# FaceNet128  → umbral ~10-12  (embeddings de 128 dims)
# FaceNet512  → umbral ~23-25  (embeddings de 512 dims)
UMBRAL_DISTANCIA = 10.0


def get_conn():
    return sqlite3.connect(DB_PATH)


# ══════════════════════════════════════════════════════════
#  REGISTRAR CARA — con ventana de vista previa
# ══════════════════════════════════════════════════════════
def register_face(student_id: int, num_fotos: int = 5):
    """
    Abre la cámara CON ventana visible para que el estudiante
    se posicione, captura num_fotos con cara detectada y
    guarda los embeddings en BD.
    """
    conn   = get_conn()
    cursor = conn.cursor()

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

    student_dir = DATASET_DIR / f"student_{student_id}"
    student_dir.mkdir(exist_ok=True)

    # Detector de caras rápido (Haar) para la vista previa
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    cap = cv2.VideoCapture(0)
    time.sleep(0.5)  # esperar que la cámara inicialice

    if not cap.isOpened():
        conn.close()
        return {"success": False, "message": "No se pudo abrir la cámara"}

    fotos_ok      = 0
    ultimo_intento = 0
    ESPERA_ENTRE   = 0.8   # segundos entre capturas

    print(f"\n📷 Registrando: {nombres} {apellidos}")
    print("   Mira a la cámara. Se capturarán 5 fotos automáticamente.")
    print("   Presiona Q para cancelar.\n")

    while fotos_ok < num_fotos:
        ret, frame = cap.read()
        if not ret:
            break

        display = frame.copy()
        gris    = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Detectar cara con Haar (rápido, solo para mostrar rect)
        caras = face_cascade.detectMultiScale(
            gris, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80)
        )

        cara_detectada = len(caras) > 0

        for (x, y, w, h) in caras:
            color = (0, 220, 100) if cara_detectada else (0, 140, 255)
            cv2.rectangle(display, (x, y), (x+w, y+h), color, 2)

        # Overlay de instrucciones
        overlay = display.copy()
        cv2.rectangle(overlay, (0, 0), (display.shape[1], 60), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.5, display, 0.5, 0, display)

        cv2.putText(display,
            f"Registrando: {nombres} {apellidos}",
            (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255,255,255), 1)

        estado = f"Fotos capturadas: {fotos_ok}/{num_fotos}"
        cv2.putText(display, estado,
            (10, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
            (0,220,100) if fotos_ok > 0 else (200,200,200), 1)

        if not cara_detectada:
            cv2.putText(display, "Acerca tu rostro a la camara",
                (10, display.shape[0] - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,140,255), 1)

        cv2.imshow(f"Registro facial — {nombres} {apellidos}", display)

        # Capturar foto si hay cara y pasó suficiente tiempo
        ahora = time.time()
        if cara_detectada and (ahora - ultimo_intento) >= ESPERA_ENTRE:
            ultimo_intento = ahora
            foto_path = str(student_dir / f"foto_{fotos_ok}.jpg")

            try:
                result = DeepFace.represent(
                    img_path          = frame,
                    model_name        = "Facenet",
                    detector_backend  = "opencv",
                    enforce_detection = True
                )

                embedding = result[0]["embedding"]

                cv2.imwrite(foto_path, frame)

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
                print(f"   ✅ Foto {fotos_ok}/{num_fotos} guardada")

                # Flash verde al capturar
                flash = display.copy()
                cv2.rectangle(flash, (0,0), (flash.shape[1], flash.shape[0]),
                              (0,220,100), 8)
                cv2.imshow(f"Registro facial — {nombres} {apellidos}", flash)
                cv2.waitKey(150)

            except Exception as e:
                print(f"   ⚠ Frame sin cara clara, reintentando... ({e})")

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print("   ❌ Registro cancelado por el usuario")
            break

    cap.release()
    cv2.destroyAllWindows()
    conn.close()

    if fotos_ok == 0:
        return {
            "success": False,
            "message": "No se detectó ninguna cara. Asegúrate de estar frente a la cámara con buena iluminación."
        }

    return {
        "success":         True,
        "message":         f"Cara registrada correctamente ({fotos_ok} fotos guardadas)",
        "fotos_guardadas": fotos_ok
    }


# ══════════════════════════════════════════════════════════
#  RECONOCER CARA EN UN FRAME
# ══════════════════════════════════════════════════════════
def recognize_face(frame):
    """
    Compara el frame con todos los encodings de la BD.
    Usa el mismo modelo (Facenet) y umbral correcto.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    try:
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

    mejor_match     = None
    menor_distancia = float("inf")

    for row in rows:
        encoding  = pickle.loads(row[1])
        distancia = np.linalg.norm(embedding_actual - encoding)

        if distancia < menor_distancia:
            menor_distancia = distancia
            mejor_match = {
                "student_id": row[0],
                "nombres":    row[2],
                "apellidos":  row[3],
                "distancia":  round(float(distancia), 4)
            }

    # Log para debug — te muestra la distancia real en consola
    if mejor_match:
        print(f"   🔍 Mejor match: {mejor_match['nombres']} "
              f"| distancia: {mejor_match['distancia']} "
              f"| umbral: {UMBRAL_DISTANCIA}")

    if mejor_match and menor_distancia < UMBRAL_DISTANCIA:
        return mejor_match

    return None


# ══════════════════════════════════════════════════════════
#  ELIMINAR ENCODINGS
# ══════════════════════════════════════════════════════════
def delete_face(student_id: int):
    import shutil
    conn   = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM face_encodings WHERE student_id = ?",
        (student_id,)
    )
    conn.commit()
    conn.close()

    student_dir = DATASET_DIR / f"student_{student_id}"
    if student_dir.exists():
        shutil.rmtree(student_dir)

    return {"success": True, "message": "Encodings eliminados"}


# ══════════════════════════════════════════════════════════
#  VERIFICAR SI TIENE CARA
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


def has_face_user(user_id: int) -> bool:
    conn   = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM user_face_encodings WHERE user_id = ?",
        (user_id,)
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0


def delete_face_user(user_id: int):
    conn   = get_conn()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM user_face_encodings WHERE user_id = ?",
        (user_id,)
    )
    conn.commit()
    conn.close()

    return {"success": True, "message": "Registro facial de usuario eliminado"}


# ══════════════════════════════════════════════════════════
#  REGISTRAR CARA DE USUARIO (admin / teacher)
# ══════════════════════════════════════════════════════════
def register_face_user(user_id: int, num_fotos: int = 5):
    conn   = get_conn()
    cursor = conn.cursor()

    cursor.execute("SELECT name, role FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()

    if not user:
        conn.close()
        return {"success": False, "message": "Usuario no encontrado"}

    name, role = user

    if role not in ("admin", "teacher"):
        conn.close()
        return {
            "success": False,
            "message": "El reconocimiento facial solo esta disponible para administradores y profesores"
        }

    cursor.execute(
        "DELETE FROM user_face_encodings WHERE user_id = ?",
        (user_id,)
    )
    conn.commit()

    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    cap = cv2.VideoCapture(0)
    time.sleep(0.5)

    if not cap.isOpened():
        conn.close()
        return {"success": False, "message": "No se pudo abrir la cámara"}

    fotos_ok       = 0
    ultimo_intento = 0
    ESPERA_ENTRE   = 0.8

    print(f"\n📷 Registrando usuario: {name} ({role})")

    while fotos_ok < num_fotos:
        ret, frame = cap.read()
        if not ret:
            break

        display = frame.copy()
        gris    = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        caras   = face_cascade.detectMultiScale(
            gris, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80)
        )

        for (x, y, w, h) in caras:
            cv2.rectangle(display, (x, y), (x+w, y+h), (0, 220, 100), 2)

        cv2.putText(display, f"Registrando: {name} | {fotos_ok}/{num_fotos}",
            (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 1)
        cv2.imshow(f"Registro — {name}", display)

        ahora = time.time()
        if len(caras) > 0 and (ahora - ultimo_intento) >= ESPERA_ENTRE:
            ultimo_intento = ahora
            try:
                result = DeepFace.represent(
                    img_path          = frame,
                    model_name        = "Facenet",
                    detector_backend  = "opencv",
                    enforce_detection = True
                )
                embedding = result[0]["embedding"]

                cursor.execute("""
                    INSERT INTO user_face_encodings (user_id, encoding, fecha_registro)
                    VALUES (?, ?, ?)
                """, (
                    user_id,
                    pickle.dumps(np.array(embedding)),
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ))
                conn.commit()
                fotos_ok += 1
                print(f"   ✅ Foto {fotos_ok}/{num_fotos}")

            except Exception as e:
                print(f"   ⚠ Reintentando... ({e})")

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    conn.close()

    if fotos_ok == 0:
        return {"success": False, "message": "No se detectó ninguna cara"}

    return {
        "success": True,
        "message": f"Cara registrada ({fotos_ok} fotos)",
        "fotos_guardadas": fotos_ok
    }


# ══════════════════════════════════════════════════════════
#  RECONOCER CARA DE USUARIO (para login)
# ══════════════════════════════════════════════════════════
def recognize_face_user(frame):
    """
    Compara el frame contra user_face_encodings.
    Devuelve dict con datos del user o None.
    """
    conn   = get_conn()
    cursor = conn.cursor()

    try:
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

    cursor.execute("""
        SELECT ufe.user_id, ufe.encoding, u.name, u.email, u.role
        FROM   user_face_encodings ufe
        JOIN   users u ON u.id = ufe.user_id
    """)
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return None

    mejor_match     = None
    menor_distancia = float("inf")

    for row in rows:
        encoding  = pickle.loads(row[1])
        distancia = np.linalg.norm(embedding_actual - encoding)
        if distancia < menor_distancia:
            menor_distancia = distancia
            mejor_match = {
                "user_id":   row[0],
                "name":      row[2],
                "email":     row[3],
                "role":      row[4],
                "distancia": round(float(distancia), 4)
            }

    print(f"   🔍 Mejor match: {mejor_match['name'] if mejor_match else 'ninguno'} "
          f"| distancia: {menor_distancia:.4f} | umbral: {UMBRAL_DISTANCIA}")

    if mejor_match and menor_distancia < UMBRAL_DISTANCIA:
        return mejor_match
    return None
