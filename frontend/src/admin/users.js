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

    body.innerHTML += `
      <tr>
        <td>${item.id}</td>
        <td>${item.name}</td>
        <td>${item.email}</td>
        <td>${item.role}</td>
        <td>
          <button
            class="danger"
            onclick="deleteUser(${item.id})">
            Eliminar
          </button>
        </td>
      </tr>
    `;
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

window.deleteUser = deleteUser;