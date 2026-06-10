import "./style.css";

document.querySelector("#app").innerHTML = `
  <div class="login-container">
    <h2>🔐 Login Sistema ML</h2>

    <input id="email" placeholder="Correo">
    <input id="password" type="password" placeholder="Contraseña">

    <button id="loginBtn">Ingresar</button>

    <p id="msg"></p>
  </div>
`;

document.addEventListener("click", async (e) => {
  if (e.target.id === "loginBtn") {

    const email = document.querySelector("#email").value;
    const password = document.querySelector("#password").value;

    try {
      const res = await fetch("http://127.0.0.1:5000/api/login", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ email, password })
      });

      const data = await res.json();

      if (data.success) {
        localStorage.setItem("user", JSON.stringify(data.user));
        localStorage.setItem("token", data.token);

        document.querySelector("#msg").innerText = "✔ Login correcto";

        setTimeout(() => {
          if (data.user.role === "admin") {
            window.location.href = "/admin.html";
          } else {
            window.location.href = "/teacher.html";
          }
        }, 500);

      } else {
        document.querySelector("#msg").innerText = "❌ Credenciales incorrectas";
      }

    } catch (error) {
      console.error(error);
      document.querySelector("#msg").innerText = "❌ Error de servidor";
    }
  }
});
