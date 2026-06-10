const API_URL = "http://127.0.0.1:5000";

export async function request(path, options = {}) {
  const token = localStorage.getItem("token");

  const response = await fetch(API_URL + path, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {})
    },
    ...options
  });

  return response.json();
}

export async function downloadReport(path) {
  const token = localStorage.getItem("token");

  const response = await fetch(API_URL + path, {
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    }
  });

  if (!response.ok) {
    alert("No se pudo descargar el reporte");
    return;
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  const disposition = response.headers.get("Content-Disposition") || "";
  const filename = disposition.match(/filename=([^;]+)/)?.[1] || "reporte.pdf";

  link.href = url;
  link.download = filename.replaceAll('"', "");
  link.click();
  URL.revokeObjectURL(url);
}
