import { request } from "./api.js";

export async function loadStudents() {

  const data =
    await request("/api/students");

  if (!data.success) return;

  const body =
    document.getElementById("studentsBody");

  body.innerHTML = "";

  data.students.forEach(student => {

    body.innerHTML += `
      <tr>
        <td>${student.codigo}</td>
        <td>${student.nombres}</td>
        <td>${student.carrera}</td>
        <td>${student.ciclo}</td>
      </tr>
    `;

  });

  document
  .getElementById("totalStudents")
  .textContent =
    data.students.length;
}