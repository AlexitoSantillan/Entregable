import {
  showView
} from "./dashboard.js";

import {
  loadUsers,
  createUser
} from "./users.js";

import {
  loadStudents,
  createStudent
} from "./students.js";

import {
  predictRisk
} from "./prediction.js";

const user =
  JSON.parse(
    localStorage.getItem("user") || "null"
  );

if (!user || user.role !== "admin") {
  window.location.href = "/";
}

document.getElementById("adminName").textContent =
  user.name;

document.getElementById("logoutBtn")
.addEventListener("click", () => {
  localStorage.removeItem("user");
  window.location.href = "/";
});

document.querySelectorAll(".nav-link")
.forEach(button => {
  button.addEventListener("click", () =>
    showView(button.dataset.view)
  );
});

document.querySelectorAll("[data-view-target]")
.forEach(button => {
  button.addEventListener("click", () =>
    showView(button.dataset.viewTarget)
  );
});

document
.getElementById("userForm")
.addEventListener("submit", createUser);

document
.getElementById("studentForm")
.addEventListener("submit", createStudent);

document
.getElementById("riskForm")
.addEventListener("submit", predictRisk);

loadUsers();
loadStudents();