import { request } from "./api.js";
const charts = {};

export function showView(viewId) {

  document
    .querySelectorAll(".view")
    .forEach(view => {
      view.classList.remove("active");
    });

  document
    .getElementById(viewId)
    .classList.add("active");

  document
    .querySelectorAll(".nav-link")
    .forEach(link => {

      if (link.dataset.view === viewId) {
        link.classList.add("active");
      } else {
        link.classList.remove("active");
      }

    });

}

export async function loadDashboard() {
  const data = await request("/api/teacher/dashboard");

  if (!data.success) return;

  document.getElementById("totalStudents").textContent =
    data.total_students;

  document.getElementById("attendanceToday").textContent =
    data.attendance_today;

  document.getElementById("riskHigh").textContent =
    data.risk_high;
}

function renderChart(id, config) {
  const canvas = document.getElementById(id);

  if (!canvas || !window.Chart) return;
  if (charts[id]) charts[id].destroy();

  charts[id] = new Chart(canvas, config);
}

export async function loadStatistics() {
  const data = await request("/api/statistics/dashboard");

  if (!data.success) return;

  renderChart("riskDistributionChart", {
    type: "doughnut",
    data: {
      labels: data.risk_distribution.map(item => item.risk),
      datasets: [{
        data: data.risk_distribution.map(item => item.total),
        backgroundColor: ["#4ADE80", "#FBBF24", "#F87171", "#0EA5E9"]
      }]
    }
  });

  renderChart("monthlyAttendanceChart", {
    type: "bar",
    data: {
      labels: data.monthly_attendance.map(item => item.month),
      datasets: [{
        label: "Asistencias",
        data: data.monthly_attendance.map(item => item.total),
        backgroundColor: "#0EA5E9"
      }]
    },
    options: { scales: { y: { beginAtZero: true } } }
  });

  renderChart("careerAverageChart", {
    type: "bar",
    data: {
      labels: data.average_by_career.map(item => item.career),
      datasets: [{
        label: "Promedio",
        data: data.average_by_career.map(item => item.average),
        backgroundColor: "#14B8A6"
      }]
    },
    options: { scales: { y: { beginAtZero: true, max: 20 } } }
  });
}
