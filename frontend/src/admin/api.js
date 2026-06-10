const API_URL = "http://127.0.0.1:5000";

export async function request(path, options = {}) {
  const response = await fetch(API_URL + path, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {})
    },
    ...options
  });

  return response.json();
}