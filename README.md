Sistema Inteligente de Prediccion de Riesgo Academico
=====================================================

Proyecto web con frontend Vite, backend Flask, base de datos SQLite,
reconocimiento facial con OpenCV y prediccion de riesgo academico con
Machine Learning.

Instalacion
-----------

Backend:

```bash
cd backend
python database/init_db.py
python app.py
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Dependencias principales
------------------------

Backend:
- Flask
- flask-cors
- SQLite
- scikit-learn
- pandas
- numpy
- opencv-python
- joblib
- reportlab
- werkzeug

Frontend:
- Vite
- Chart.js por CDN

Usuarios y roles
----------------

Roles disponibles:
- admin: administra usuarios, estudiantes, reportes y dashboard institucional.
- teacher: consulta estudiantes, registra asistencia facial y actualiza datos academicos.
- student: rol reservado para acceso estudiantil.

La autenticacion devuelve un token firmado. El frontend lo guarda en
localStorage y lo envia como `Authorization: Bearer <token>`.

Seguridad
---------

Las contrasenas se guardan con `generate_password_hash()` y se validan con
`check_password_hash()`. Si un usuario antiguo inicia sesion con una contrasena
en texto plano, el backend la migra automaticamente a hash.

El control de acceso esta en backend mediante decoradores por rol:
- `/api/admin/*`: requiere admin.
- `/api/teacher/*`: requiere teacher.
- `/api/students`: lectura para admin/teacher, escritura para admin.
- `/api/reports/*`: requiere admin o teacher.
- `/api/statistics/dashboard`: requiere admin o teacher.

Flujo de reconocimiento facial
------------------------------

El sistema captura imagen desde camara, genera encodings faciales y los guarda
en SQLite. El panel profesor usa el stream de asistencia para reconocer
estudiantes y registrar asistencia del dia. El panel administrador permite
registrar o eliminar rostro para usuarios admin/profesor cuando aplique.

Flujo de Machine Learning
-------------------------

El servicio de prediccion intenta cargar `ml_training/model.pkl` con joblib.
Si el archivo existe y es valido, usa `model.predict()` para obtener el nivel
de riesgo academico. Si el modelo expone `predict_proba()`, tambien devuelve
porcentaje de confianza.

Si el modelo no esta disponible o esta incompleto, el sistema mantiene un
fallback heuristico para no romper el flujo del frontend.

Reportes PDF
------------

Los reportes se generan con ReportLab y se descargan desde el dashboard admin
y el panel profesor:
- `/api/reports/students.pdf`
- `/api/reports/attendance.pdf`
- `/api/reports/risk.pdf`

Dashboard estadistico
---------------------

Los graficos se renderizan con Chart.js y consumen datos desde Flask:
- Distribucion de riesgo academico.
- Asistencia mensual.
- Promedio por carrera.

Rutas nuevas principales
------------------------

- `GET /api/reports/students.pdf`
- `GET /api/reports/attendance.pdf`
- `GET /api/reports/risk.pdf`
- `GET /api/statistics/dashboard`
- `GET /api/admin/dashboard`

Verificacion
------------

Comandos recomendados antes de entregar:

```bash
cd backend
python -m py_compile app.py routes/auth_routes.py routes/admin_routes.py routes/student_routes.py routes/ml_routes.py routes/teacher_routes.py routes/camera_routes.py routes/report_routes.py routes/statistics_routes.py services/ml_service.py database/init_db.py camera/face_recognition.py

cd ../frontend
npm run build
```
