import { request } from "./api.js";
import { loadDashboard } from "./dashboard.js";

const riskClass = {
  bajo: "pill-green",
  medio: "pill-yellow",
  alto: "pill-red"
};

export async function loadStudents() {

  const data =
    await request("/api/students");

  if (!data.success) return;

  const body =
    document.getElementById("studentsBody");

  body.innerHTML = "";

  data.students.forEach(student => {
    const risk = student.riesgo || "SIN_EVALUAR";
    const riskPill = riskClass[String(risk).toLowerCase()] || "pill-blue";

    body.innerHTML += `
      <tr>
        <td>${student.codigo}</td>
        <td>${student.nombres}</td>
        <td>${student.apellidos}</td>
        <td>${student.carrera}</td>
        <td>${student.ciclo}</td>
        <td>
          <input id="promedio-${student.id}" type="number" min="0" max="20" step="0.1" value="${student.promedio ?? 0}">
        </td>
        <td>
          <input id="asistencia-${student.id}" type="number" min="0" max="100" step="1" value="${student.asistencia ?? 0}">
        </td>
        <td>
          <input id="tareas-${student.id}" type="number" min="0" step="1" value="${student.tareas ?? 0}">
        </td>
        <td>
          <input id="participacion-${student.id}" type="number" min="0" max="100" step="1" value="${student.participacion ?? 0}">
        </td>
        <td><span class="pill ${riskPill}">${risk}</span></td>
        <td style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="btn btn-primary" onclick="updateAcademicData(${student.id})">Guardar</button>
          <button class="btn btn-secondary" onclick="viewStudentPrediction(${student.id})">PredicciÃ³n</button>
        </td>
      </tr>
    `;

  });

  document
  .getElementById("totalStudents")
  .textContent =
    data.students.length;
}

export async function updateAcademicData(studentId) {

  const data = await request(`/api/teacher/students/${studentId}/academic`, {
    method: "PUT",
    body: JSON.stringify({
      promedio: Number(document.getElementById(`promedio-${studentId}`).value),
      asistencia: Number(document.getElementById(`asistencia-${studentId}`).value),
      tareas: Number(document.getElementById(`tareas-${studentId}`).value),
      participacion: Number(document.getElementById(`participacion-${studentId}`).value)
    })
  });

  if (!data.success) {
    alert(data.message || "No se pudo actualizar el rendimiento academico");
    return;
  }

  showPredictionResult(data.prediction);
  await loadStudents();
  await loadDashboard();
}

export async function viewStudentPrediction(studentId) {

  const data = await request(`/api/prediction/${studentId}`);

  if (!data.success) {
    alert(data.message || "No se pudo consultar la prediccion");
    return;
  }

  document.getElementById("promedio").value = data.student.promedio ?? 0;
  document.getElementById("asistencia").value = data.student.asistencia ?? 0;
  document.getElementById("tareas").value = data.student.tareas ?? 0;
  document.getElementById("participacion").value = data.student.participacion ?? 0;

  showPredictionResult(data.prediction);
  openPredictionView();
}

function showPredictionResult(prediction) {
  document.getElementById("riskLevel").textContent = prediction.risk;
  document.getElementById("predictionResult").textContent = `${prediction.score}%`;
  document.getElementById("riskRecommendation").textContent = prediction.recommendation;
}

function openPredictionView() {
  document.querySelectorAll(".nav-link").forEach(link => {
    link.classList.toggle("active", link.dataset.view === "predictionView");
  });

  document.querySelectorAll(".view").forEach(view => {
    view.classList.toggle("active", view.id === "predictionView");
  });
}

window.updateAcademicData = updateAcademicData;
window.viewStudentPrediction = viewStudentPrediction;
