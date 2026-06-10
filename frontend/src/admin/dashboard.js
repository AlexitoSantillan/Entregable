import { request } from "./api.js";

export let cachedUsers = [];
export let cachedStudents = [];
const charts = {};

export function showView(viewId) {
  document.querySelectorAll(".nav-link").forEach((item) => {
    item.classList.toggle("active", item.dataset.view === viewId);
  });

  document.querySelectorAll(".view").forEach((item) => {
    item.classList.toggle("active", item.id === viewId);
  });
}

export function setProgress(barId, labelId, value) {
  const percent = Math.max(0, Math.min(100, Math.round(value)));

  document.getElementById(barId).style.width = percent + "%";
  document.getElementById(labelId).textContent = percent + "%";
}

export function updateDashboard() {

  const totalUsers = cachedUsers.length;

  const totalTeachers =
    cachedUsers.filter(u => u.role === "teacher").length;

  const studentCoverage =
    cachedStudents.length === 0
      ? 0
      : Math.min(100, (cachedStudents.length / 50) * 100);

  const teacherRatio =
    totalUsers === 0
      ? 0
      : (totalTeachers / totalUsers) * 100;

  setProgress(
    "studentCoverageBar",
    "studentCoverageLabel",
    studentCoverage
  );

  setProgress(
    "teacherRatioBar",
    "teacherRatioLabel",
    teacherRatio
  );

  const recentBody =
    document.getElementById("recentBody");

  const recentUsers =
    cachedUsers.slice(0, 3).map(item => ({
      type: "Usuario",
      name: item.name,
      detail: item.role
    }));

  const recentStudents =
    cachedStudents.slice(0, 3).map(item => ({
      type: "Estudiante",
      name: `${item.nombres} ${item.apellidos}`,
      detail: item.carrera
    }));

  const recentItems =
    [...recentUsers, ...recentStudents].slice(0, 5);

  if (recentItems.length === 0) {
    recentBody.innerHTML =
      `<tr><td colspan="3">Sin datos cargados</td></tr>`;
    return;
  }

  recentBody.innerHTML =
    recentItems.map(item => `
      <tr>
        <td>${item.type}</td>
        <td>${item.name}</td>
        <td>${item.detail}</td>
      </tr>
    `).join("");
}

function renderChart(id, config) {
  const canvas = document.getElementById(id);

  if (!canvas || !window.Chart) return;
  if (charts[id]) charts[id].destroy();

  charts[id] = new Chart(canvas, config);
}

export async function loadAdminDashboard() {
  const [metrics, statistics] = await Promise.all([
    request("/api/admin/dashboard"),
    request("/api/statistics/dashboard")
  ]);

  if (metrics.success) {
    document.getElementById("totalStudents").textContent =
      metrics.total_students;
    document.getElementById("totalTeachers").textContent =
      metrics.total_teachers;
    document.getElementById("attendanceToday").textContent =
      metrics.attendance_today;
    document.getElementById("highRiskStudents").textContent =
      metrics.high_risk_students;
  }

  if (!statistics.success) return;

  renderChart("riskDistributionChart", {
    type: "doughnut",
    data: {
      labels: statistics.risk_distribution.map(item => item.risk),
      datasets: [{
        data: statistics.risk_distribution.map(item => item.total),
        backgroundColor: ["#4ADE80", "#FBBF24", "#F87171", "#0EA5E9"]
      }]
    }
  });

  renderChart("monthlyAttendanceChart", {
    type: "bar",
    data: {
      labels: statistics.monthly_attendance.map(item => item.month),
      datasets: [{
        label: "Asistencias",
        data: statistics.monthly_attendance.map(item => item.total),
        backgroundColor: "#0EA5E9"
      }]
    },
    options: { scales: { y: { beginAtZero: true } } }
  });

  renderChart("careerAverageChart", {
    type: "bar",
    data: {
      labels: statistics.average_by_career.map(item => item.career),
      datasets: [{
        label: "Promedio",
        data: statistics.average_by_career.map(item => item.average),
        backgroundColor: "#14B8A6"
      }]
    },
    options: { scales: { y: { beginAtZero: true, max: 20 } } }
  });
}
