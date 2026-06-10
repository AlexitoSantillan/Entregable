import { request } from "./api.js";

export let cachedUsers = [];
export let cachedStudents = [];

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