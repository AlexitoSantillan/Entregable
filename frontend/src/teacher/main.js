import { showView } from "./dashboard.js";

import { loadStudents } from "./students.js";

import { startCamera } from "./attendance.js";

import { predict } from "./prediction.js";

const user =
JSON.parse(
localStorage.getItem("user") || "null"
);

if (!user || user.role !== "teacher") {

  window.location.href = "/";

}

document
.getElementById("teacherName")
.textContent =
user.name;

document
.getElementById("logoutBtn")
.addEventListener("click", () => {

  localStorage.removeItem("user");

  window.location.href = "/";

});

document
.querySelectorAll(".nav-link")
.forEach(button => {

  button.addEventListener("click", () => {

    showView(button.dataset.view);

  });

});

document
.getElementById("startCameraBtn")
.addEventListener("click", startCamera);

document
.getElementById("predictionForm")
.addEventListener("submit", predict);

loadStudents();