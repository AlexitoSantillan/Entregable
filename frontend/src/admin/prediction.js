import { request } from "./api.js";

export async function predictRisk(event) {

  event.preventDefault();

  const data =
    await request("/api/predict", {
      method: "POST",
      body: JSON.stringify({
        promedio: Number(
          document.getElementById("riskAverage").value
        ),
        asistencia: Number(
          document.getElementById("riskAttendance").value
        ),
        tareas_pendientes: Number(
          document.getElementById("riskPending").value
        ),
        participacion: Number(
          document.getElementById("riskParticipation").value
        )
      })
    });

  if (!data.success) {

    document.getElementById(
      "riskRecommendation"
    ).textContent =
      data.message;

    return;
  }

  document.getElementById("riskLevel").textContent =
    data.prediction.risk;

  document.getElementById("riskScore").textContent =
    data.prediction.score + "%";

  document.getElementById("riskRecommendation").textContent =
    data.prediction.recommendation;
}