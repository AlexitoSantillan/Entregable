from flask import Blueprint, Response, request, jsonify
import cv2
import time

from camera.face_recognition  import (
    register_face,
    delete_face,
    has_face,
    register_face_user,
    delete_face_user,
    has_face_user
)
from camera.attendance_camera import (
    gen_attendance_frames,
    get_asistencias_hoy,
    get_historial_estudiante
)
from services.camera_service import service_face_status

camera_bp = Blueprint('camera_bp', __name__)


# ══════════════════════════════════════════════════════════
#  STREAM BÁSICO (el que ya tenías)
#  GET /api/camera/video
# ══════════════════════════════════════════════════════════
def gen_frames():
    camera = cv2.VideoCapture(0)
    time.sleep(1)

    if not camera.isOpened():
        print("❌ No se pudo abrir la cámara")
        return

    while True:
        success, frame = camera.read()

        if not success:
            print("❌ Frame fallido")
            break

        ret, buffer = cv2.imencode('.jpg', frame)

        if not ret:
            continue

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n'
            + buffer.tobytes()
            + b'\r\n'
        )

    camera.release()


@camera_bp.route('/video')
def video():
    """Stream de cámara simple sin reconocimiento."""
    return Response(
        gen_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


# ══════════════════════════════════════════════════════════
#  STREAM CON RECONOCIMIENTO FACIAL
#  GET /api/camera/attendance/stream
# ══════════════════════════════════════════════════════════
@camera_bp.route('/attendance/stream')
def attendance_stream():
    """
    Stream de cámara con reconocimiento facial activo.
    Dibuja nombre del estudiante y registra asistencia.
    """
    return Response(
        gen_attendance_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


# ══════════════════════════════════════════════════════════
#  REGISTRAR CARA DE UN ESTUDIANTE
#  POST /api/camera/register/<student_id>
# ══════════════════════════════════════════════════════════
@camera_bp.route('/register/<int:student_id>', methods=['POST'])
def register(student_id):
    """
    Captura fotos del estudiante y guarda su encoding facial.
    Body JSON opcional: { "num_fotos": 5 }
    """
    body     = request.get_json(silent=True) or {}
    num_fotos = int(body.get('num_fotos', 5))

    resultado = register_face(student_id, num_fotos)

    return jsonify(resultado), (200 if resultado['success'] else 400)


# ══════════════════════════════════════════════════════════
#  VERIFICAR SI TIENE CARA REGISTRADA
#  GET /api/camera/has-face/<student_id>
# ══════════════════════════════════════════════════════════
@camera_bp.route('/has-face/<int:student_id>', methods=['GET'])
def check_face(student_id):
    """Verifica si un estudiante tiene cara registrada en BD."""
    tiene = has_face(student_id)
    return jsonify({
        "success":    True,
        "has_face":   tiene,
        "student_id": student_id
    })


@camera_bp.route('/face-status', methods=['GET'])
def face_status():
    """Lista todos los estudiantes con indicador de cara registrada."""
    return jsonify(service_face_status())


@camera_bp.route('/register-user/<int:user_id>', methods=['POST'])
def register_user(user_id):
    """
    Captura fotos de un usuario admin/profesor y guarda su encoding facial.
    Body JSON opcional: { "num_fotos": 5 }
    """
    body = request.get_json(silent=True) or {}
    num_fotos = int(body.get('num_fotos', 5))

    resultado = register_face_user(user_id, num_fotos)

    return jsonify(resultado), (200 if resultado['success'] else 400)


@camera_bp.route('/user-has-face/<int:user_id>', methods=['GET'])
def check_user_face(user_id):
    """Verifica si un usuario admin/profesor tiene cara registrada."""
    tiene = has_face_user(user_id)
    return jsonify({
        "success": True,
        "has_face": tiene,
        "user_id": user_id
    })


@camera_bp.route('/user-face/<int:user_id>', methods=['DELETE'])
def delete_user_face(user_id):
    """Elimina todos los encodings faciales de un usuario admin/profesor."""
    resultado = delete_face_user(user_id)
    return jsonify(resultado)


# ══════════════════════════════════════════════════════════
#  ELIMINAR CARA DE UN ESTUDIANTE
#  DELETE /api/camera/face/<student_id>
# ══════════════════════════════════════════════════════════
@camera_bp.route('/face/<int:student_id>', methods=['DELETE'])
def delete(student_id):
    """Elimina todos los encodings faciales de un estudiante."""
    resultado = delete_face(student_id)
    return jsonify(resultado)


# ══════════════════════════════════════════════════════════
#  ASISTENCIAS DE HOY
#  GET /api/camera/attendance/today
# ══════════════════════════════════════════════════════════
@camera_bp.route('/attendance/today', methods=['GET'])
def attendance_today():
    """Retorna lista de asistencias registradas hoy."""
    asistencias = get_asistencias_hoy()
    return jsonify({
        "success":     True,
        "asistencias": asistencias,
        "total":       len(asistencias)
    })


# ══════════════════════════════════════════════════════════
#  HISTORIAL DE UN ESTUDIANTE
#  GET /api/camera/attendance/history/<student_id>
# ══════════════════════════════════════════════════════════
@camera_bp.route('/attendance/history/<int:student_id>', methods=['GET'])
def attendance_history(student_id):
    """Retorna historial completo de asistencia de un estudiante."""
    historial = get_historial_estudiante(student_id)
    return jsonify({
        "success":    True,
        "student_id": student_id,
        "historial":  historial,
        "total":      len(historial)
    })
