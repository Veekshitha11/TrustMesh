// ============================================================
// TRUSTMESH - API SERVICE
// ============================================================
// This file manages:
// - Communication with the FastAPI backend
// - Local and deployed backend URLs
// - Operator authentication
// - Request timeouts
// - API error handling
// ============================================================


// Import Axios for HTTP communication
import axios from "axios";


// ============================================================
// OPERATOR AUTHENTICATION
// ============================================================

// Store the operator key only in browser memory.
// Refreshing the browser automatically clears the key.
let operatorKey = "";


// Update the operator key after authentication.
// Passing an empty string clears operator access.
export function setOperatorKey(key) {
  operatorKey = key.trim();
}


// ============================================================
// BACKEND URL CONFIGURATION
// ============================================================

// Read the deployed backend URL from Vite environment variables.
//
// During local development, use the local FastAPI server.
//
// Example deployed environment variable:
// VITE_API_URL=https://trustmesh-backend.onrender.com/api

const api = axios.create({

  // Remove extra spaces and trailing slashes from the URL
  baseURL: (
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:8000/api"
  )
    .trim()
    .replace(/\/+$/, ""),

  // Default request timeout of 30 seconds
  timeout: 30000,
});


// ============================================================
// REQUEST INTERCEPTOR
// ============================================================

// Automatically attach the operator authentication key
// when making requests to protected backend endpoints.

api.interceptors.request.use((config) => {

  // Retrieve the current API endpoint
  const path = config.url || "";

  // Identify requests that execute security simulations.
  // Reading attack history and statistics remains public.
  const simulation =
    config.method === "post" &&
    path.startsWith("/attacks/");


  // Security simulations run in separate processes.
  // Allow additional time for all three simulations to finish.
  if (simulation) {
    config.timeout = 90000;
  }


  // Protected endpoints include:
  // - Human supervision controls
  // - Task execution
  // - Security simulation execution

  if (
    operatorKey &&
    (
      simulation ||
      path.startsWith("/control/") ||
      path === "/tasks/execute"
    )
  ) {

    // Send the operator key through a request header
    config.headers["x-operator-key"] = operatorKey;
  }


  // Continue sending the configured HTTP request
  return config;
});


// ============================================================
// API ERROR HANDLING
// ============================================================

// Convert backend errors into readable messages
// that can be displayed in the React interface.

export function getError(error) {

  // Retrieve the error detail returned by FastAPI
  const detail = error.response?.data?.detail;


  // Handle normal FastAPI error messages
  if (typeof detail === "string") {
    return detail;
  }


  // Handle multiple Pydantic request validation errors
  if (Array.isArray(detail)) {

    return detail
      .map((item) => item.msg)
      .join(", ");
  }


  // Handle requests that exceed the configured timeout
  if (error.code === "ECONNABORTED") {

    return (
      "Request timed out. " +
      "Check the current status before retrying."
    );
  }


  // Handle network failures and unavailable backend services
  return "Unable to connect to the backend.";
}


// ============================================================
// EXPORT API INSTANCE
// ============================================================

// Export the configured Axios instance so that all pages
// can communicate through the same API service.

export default api;