import { request } from "./api.js";
import {
  cachedStudents,
  updateDashboard
} from "./dashboard.js";

export async function loadStudents() {

  const data =
    await request("/api/students");

  if (!data.success) return;

  cachedStudents.length = 0;
  cachedStudents.push(...data.students);

  document.getElementById("totalStudents").textContent =
    data.students.length;

  const body =
    document.getElementById("studentsBody");

  body.innerHTML = "";

  data.students.forEach(item => {

    body.innerHTML += `
      <tr>
        <td>${item.id}</td>
        <td>${item.codigo}</td>
        <td>${item.nombres}</td>
        <td>${item.apellidos}</td>
        <td>${item.carrera}</td>
        <td>${item.ciclo}</td>
        <td style="display:flex;gap:6px;">
          <button
            class="edit"
            onclick="editStudent(${item.id})">
            Editar
          </button>
          <button
            class="danger"
            onclick="deleteStudent(${item.id})">
            Eliminar
          </button>
        </td>
      </tr>
    `;
  });

  updateDashboard();
}

export async function createStudent(event) {

  event.preventDefault();

  const editingId =
    document.getElementById("studentForm")
      .dataset.editingId;

  // Si hay un ID en edición, actualiza en lugar de crear
  if (editingId) {
    await updateStudent(Number(editingId), event);
    return;
  }

  const data =
    await request("/api/students", {
      method: "POST",
      body: JSON.stringify({
        codigo:    document.getElementById("studentCode").value,
        nombres:   document.getElementById("studentNames").value,
        apellidos: document.getElementById("studentLastnames").value,
        carrera:   document.getElementById("studentCareer").value,
        ciclo:     Number(document.getElementById("studentCycle").value)
      })
    });

  document.getElementById("studentMessage").textContent =
    data.message || "";

  if (data.success) {
    event.target.reset();
    loadStudents();
  }
}

async function updateStudent(id, event) {

  const data =
    await request("/api/students/" + id, {
      method: "PUT",
      body: JSON.stringify({
        codigo:    document.getElementById("studentCode").value,
        nombres:   document.getElementById("studentNames").value,
        apellidos: document.getElementById("studentLastnames").value,
        carrera:   document.getElementById("studentCareer").value,
        ciclo:     Number(document.getElementById("studentCycle").value)
      })
    });

  document.getElementById("studentMessage").textContent =
    data.message || "";

  if (data.success) {
    cancelEdit();
    loadStudents();
  }
}

export function editStudent(id) {

  const student =
    cachedStudents.find(s => s.id === id);

  if (!student) return;

  // Llenar el formulario con los datos del estudiante
  document.getElementById("studentCode").value      = student.codigo;
  document.getElementById("studentNames").value     = student.nombres;
  document.getElementById("studentLastnames").value = student.apellidos;
  document.getElementById("studentCareer").value    = student.carrera;
  document.getElementById("studentCycle").value     = student.ciclo;

  // Marcar el formulario como modo edición
  const form = document.getElementById("studentForm");
  form.dataset.editingId = id;

  // Cambiar el botón y mostrar opción de cancelar
  const submitBtn = form.querySelector("button[type='submit']");
  submitBtn.textContent = "Guardar cambios";
  submitBtn.style.background = "#8B5CF6";

  // Agregar botón cancelar si no existe
  if (!document.getElementById("cancelEditBtn")) {
    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.id = "cancelEditBtn";
    cancelBtn.textContent = "Cancelar";
    cancelBtn.className = "btn-cancel";
    cancelBtn.onclick = cancelEdit;
    submitBtn.insertAdjacentElement("afterend", cancelBtn);
  }

  document.getElementById("studentMessage").textContent =
    `Editando estudiante: ${student.nombres} ${student.apellidos}`;

  // Hacer scroll al formulario
  form.scrollIntoView({ behavior: "smooth", block: "start" });
}

function cancelEdit() {

  const form = document.getElementById("studentForm");
  form.reset();
  delete form.dataset.editingId;

  const submitBtn = form.querySelector("button[type='submit']");
  submitBtn.textContent = "Crear estudiante";
  submitBtn.style.background = "";

  const cancelBtn = document.getElementById("cancelEditBtn");
  if (cancelBtn) cancelBtn.remove();

  document.getElementById("studentMessage").textContent = "";
}

export async function deleteStudent(id) {

  if (!confirm("¿Eliminar estudiante?")) return;

  const data =
    await request("/api/students/" + id, {
      method: "DELETE"
    });

  document.getElementById("studentMessage").textContent =
    data.message || "";

  loadStudents();
}

window.editStudent   = editStudent;
window.deleteStudent = deleteStudent;