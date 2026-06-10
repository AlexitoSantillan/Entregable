from io import BytesIO
from pathlib import Path
import sqlite3

from flask import Blueprint, Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from services.ml_service import predict_academic_risk
from utils.auth import staff_required


report_bp = Blueprint("reports", __name__)
DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite"


def get_db():
    return sqlite3.connect(DB_PATH)


def pdf_response(filename, title, headers, rows):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        rightMargin=24,
        leftMargin=24,
        topMargin=24,
        bottomMargin=24
    )
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(title, styles["Title"]),
        Spacer(1, 12)
    ]

    table = Table([headers, *rows], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0EA5E9")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#F8FAFC")
        ]),
    ]))

    elements.append(table)
    doc.build(elements)
    buffer.seek(0)

    return Response(
        buffer.getvalue(),
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


@report_bp.route("/api/reports/students.pdf", methods=["GET"])
@staff_required
def students_report():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT codigo, nombres, apellidos, carrera, ciclo,
               promedio, asistencia, tareas, participacion, riesgo
        FROM students
        ORDER BY apellidos, nombres
    """)
    rows = cursor.fetchall()
    conn.close()

    return pdf_response(
        "reporte_estudiantes.pdf",
        "Reporte de estudiantes",
        ["Codigo", "Nombres", "Apellidos", "Carrera", "Ciclo", "Prom.",
         "Asist. %", "Tareas", "Particip.", "Riesgo"],
        rows
    )


@report_bp.route("/api/reports/attendance.pdf", methods=["GET"])
@staff_required
def attendance_report():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.fecha, a.hora, s.codigo, s.nombres, s.apellidos,
               s.carrera, a.estado
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        ORDER BY a.fecha DESC, a.hora DESC
    """)
    rows = cursor.fetchall()
    conn.close()

    return pdf_response(
        "reporte_asistencia.pdf",
        "Reporte de asistencia",
        ["Fecha", "Hora", "Codigo", "Nombres", "Apellidos", "Carrera", "Estado"],
        rows
    )


@report_bp.route("/api/reports/risk.pdf", methods=["GET"])
@staff_required
def risk_report():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT codigo, nombres, apellidos, carrera,
               promedio, asistencia, tareas, participacion
        FROM students
        ORDER BY carrera, apellidos, nombres
    """)
    students = cursor.fetchall()
    conn.close()

    rows = []
    for student in students:
        prediction = predict_academic_risk({
            "promedio": student[4],
            "asistencia": student[5],
            "tareas_pendientes": student[6],
            "participacion": student[7],
        })
        rows.append([
            student[0],
            student[1],
            student[2],
            student[3],
            student[4],
            student[5],
            student[6],
            student[7],
            prediction["risk"],
            prediction.get("confidence") or prediction["score"],
        ])

    return pdf_response(
        "reporte_riesgo_academico.pdf",
        "Reporte de riesgo academico",
        ["Codigo", "Nombres", "Apellidos", "Carrera", "Prom.", "Asist. %",
         "Tareas", "Particip.", "Riesgo", "Conf./Score"],
        rows
    )
