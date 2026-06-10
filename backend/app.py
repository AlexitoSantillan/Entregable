from flask import Flask
from flask_cors import CORS

from routes.auth_routes    import auth_bp
from routes.admin_routes   import admin_bp
from routes.student_routes import student_bp
from routes.ml_routes      import ml_bp
from routes.teacher_routes import teacher_bp
from routes.camera_routes  import camera_bp
from routes.statistics_routes import statistics_bp
from routes.report_routes import report_bp

app = Flask(__name__)
app.secret_key = "secret123"

CORS(app)

app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(student_bp)
app.register_blueprint(ml_bp)
app.register_blueprint(teacher_bp)
app.register_blueprint(camera_bp, url_prefix="/api/camera")
app.register_blueprint(statistics_bp)
app.register_blueprint(report_bp)

@app.route("/")
def home():
    return {
        "status":  "ok",
        "message": "API Flask funcionando"
    }

if __name__ == "__main__":
    app.run(debug=True)
