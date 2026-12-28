// Axios handles communication with our FastAPI backend
import axios from "axios";

// Keep the operator key only in memory
// Refreshing the browser clears the key
let operatorKey = "";

// Update the current operator key
export function setOperatorKey(key) {
  operatorKey = key.trim();
}

// Create a reusable API client
const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:8000/api",

  timeout: 30000,
});

// Attach operator authentication only to protected endpoints
api.interceptors.request.use((config) => {
  const path = config.url || "";

  if (
    path.startsWith("/control/") ||
    path === "/tasks/execute"
  ) {
    config.headers["x-operator-key"] = operatorKey;
  }

  return config;
});

// Convert API errors into readable messages
export function getError(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(", ");
  }

  return "Unable to connect to the backend.";
}

export default api;