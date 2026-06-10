import { request } from "./api.js";
import {
  cachedUsers,
  updateDashboard
} from "./dashboard.js";

export async function loadUsers() {

  const data = await request("/api/users");

  if (!data.success) return;

  cachedUsers.length = 0;
  cachedUsers.push(...data.users);

  document.getElementById("totalUsers").textContent =
    data.users.length;

  document.getElementById("totalAdmins").textContent =
    data.users.filter(x => x.role === "admin").length;

  document.getElementById("totalTeachers").textContent =
    data.users.filter(x => x.role === "teacher").length;

  const body =
    document.getElementById("usersBody");

  body.innerHTML = "";

  data.users.forEach(item => {
    const canUseFaceLogin =
      item.role === "admin" || item.role === "teacher";

    const faceStatus = canUseFaceLogin
      ? item.has_face
        ? '<span class="pill pill-green">Registrado</span>'
        : '<span class="pill pill-yellow">Sin registrar</span>'
      : '<span class="pill pill-blue">No aplica</span>';

    const faceAction = canUseFaceLogin
      ? item.has_face
        ? `<button class="btn-face-del" data-user-face-action="delete" data-user-id="${item.id}">Eliminar rostro</button>`
        : `<button class="btn-face-reg" data-user-face-action="register" data-user-id="${item.id}">Registrar rostro</button>`
      : "";

    body.innerHTML += `
      <tr>
        <td>${item.id}</td>
        <td>${item.name}</td>
        <td>${item.email}</td>
        <td>${item.role}</td>
        <td>${faceStatus}</td>
        <td style="display:flex;gap:6px;flex-wrap:wrap;">
          ${faceAction}
          <button
            class="danger"
            onclick="deleteUser(${item.id})">
            Eliminar
          </button>
        </td>
      </tr>
    `;
  });

  body.querySelectorAll("[data-user-face-action]")
  .forEach(button => {
    const id = Number(button.dataset.userId);
    const item = cachedUsers.find(user => user.id === id);

    if (!item) return;

    button.addEventListener("click", () => {
      if (button.dataset.userFaceAction === "register") {
        registerUserFace(item.id, item.name);
      } else {
        deleteUserFace(item.id, item.name);
      }
    });
  });

  updateDashboard();
}

export async function createUser(event) {

  event.preventDefault();

  const data = await request("/api/users", {
    method: "POST",
    body: JSON.stringify({
      name: document.getElementById("userName").value,
      email: document.getElementById("userEmail").value,
      password: document.getElementById("userPassword").value,
      role: document.getElementById("userRole").value
    })
  });

  document.getElementById("userMessage").textContent =
    data.message || "";

  if (data.success) {
    event.target.reset();
    loadUsers();
  }
}

export async function deleteUser(id) {

  if (!confirm("¿Eliminar usuario?")) return;

  const data =
    await request("/api/users/" + id, {
      method: "DELETE"
    });

  document.getElementById("userMessage").textContent =
    data.message || "";

  loadUsers();
}

export async function registerUserFace(id, name) {

  if (!confirm(`Registrar rostro de ${name}? Coloca a la persona frente a la camara antes de continuar.`)) return;

  document.getElementById("userMessage").textContent =
    `Capturando rostro de ${name}...`;

  const data = await request(`/api/camera/register-user/${id}`, {
    method: "POST"
  });

  document.getElementById("userMessage").textContent =
    data.message || "";

  loadUsers();
}

export async function deleteUserFace(id, name) {

  if (!confirm(`Eliminar rostro registrado de ${name}?`)) return;

  const data = await request(`/api/camera/user-face/${id}`, {
    method: "DELETE"
  });

  document.getElementById("userMessage").textContent =
    data.message || "";

  loadUsers();
}

window.deleteUser = deleteUser;
window.registerUserFace = registerUserFace;
window.deleteUserFace = deleteUserFace;
