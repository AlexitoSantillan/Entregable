from flask import Blueprint, Response
import cv2
import time

camera_bp = Blueprint('camera_bp', __name__)

def gen_frames():
    camera = cv2.VideoCapture(0)

    # 🔥 espera a que inicialice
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

        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

    camera.release()

@camera_bp.route('/video')
def video():
    return Response(gen_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')