function startCamera() {
  const video = document.getElementById("cameraStream");

  console.log("click OK");

  video.src = "http://127.0.0.1:5000/video";

  document.getElementById("cameraStatus").innerText =
    "Cámara iniciada";
}

window.startCamera = startCamera;