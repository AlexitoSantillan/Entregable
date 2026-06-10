import { request } from "./api.js";

export async function predict(event) {

  event.preventDefault();

  const data =
    await request("/api/predict", {

      method: "POST",

      body: JSON.stringify({

        promedio:
          Number(document.getElementById("promedio").value),

        asistencia:
          Number(document.getElementById("asistencia").value),

        tareas_pendientes:
          Number(document.getElementById("tareas").value),

        participacion:
          Number(document.getElementById("participacion").value)

      })

    });

  if (!data.success) return;

  document
  .getElementById("predictionResult")
  .innerText =
    `${data.prediction.risk} - ${data.prediction.score}%`;
}