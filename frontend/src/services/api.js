// ============================================================
// TRUSTMESH - API SERVICE
// ============================================================
// Supports:
// - Public dashboard access
// - Authenticated operator access
// - Temporary isolated demo sessions
// - Automatic request routing
// - API error handling
// ============================================================

import axios from "axios";


// ============================================================
// BACKEND CONFIGURATION
// ============================================================

// Read the deployed backend URL from environment variables.
// Use the local FastAPI server during development.

const baseURL = (
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000/api"
)
  .trim()
  .replace(/\/+$/, "");


// Create the shared Axios instance
const api = axios.create({
  baseURL,

  // Allow additional time for server startup and simulations
  timeout: 90000,
});


// ============================================================
// AUTHENTICATION STATE
// ============================================================

// Store the operator key only in browser memory
let operatorKey = "";

// Store the temporary demo session token
let token = "";


// Update or clear the operator key
export function setOperatorKey(key) {
  operatorKey = key.trim();
}


// ============================================================
// START DEMO MODE
// ============================================================

export async function startDemo() {

  // Request a new isolated session from the backend
  const response = await axios.post(
    `${baseURL}/demo/start`,
    {},
    {
      timeout: 90000,
    }
  );

  // Ensure the backend returned a valid session
  if (!response.data?.token) {
    throw new Error("Missing demo session");
  }

  // Remove any previous operator credentials
  operatorKey = "";

  // Store the temporary demo token
  token = response.data.token;

  // Return session information
  return response.data;
}


// ============================================================
// EXIT DEMO MODE
// ============================================================

export function endDemo() {

  // Preserve the old token for the cleanup request
  const oldToken = token;

  // Immediately return the frontend to public mode
  token = "";

  // Ask the backend to remove the temporary environment
  if (oldToken) {

    axios.post(
      `${baseURL}/demo/call`,
      {
        token: oldToken,
        action: "/exit",
      }
    ).catch(() => {
      // Expired sessions are also cleaned up by the backend
    });
  }
}


// ============================================================
// AUTOMATIC REQUEST ROUTING
// ============================================================

api.interceptors.request.use((config) => {

  // Retrieve the requested API path
  const path = config.url || "";


  // ----------------------------------------------------------
  // DEMO MODE
  // ----------------------------------------------------------

  // Route demo requests through the isolated backend session.
  // Health checks continue using the normal backend endpoint.

  if (token && path !== "/health") {

    // Separate the API path from pagination parameters
    const [action, query] = path.split("?");

    // Read optional query parameters
    const params = new URLSearchParams(query);

    // Prepare the isolated demo request
    const body = {
      token,
      action,
    };


    // Preserve task history pagination
    if (params.has("limit")) {

      body.limit = Number(
        params.get("limit")
      );
    }

    if (params.has("offset")) {

      body.offset = Number(
        params.get("offset")
      );
    }


    // Forward the synthetic sales dataset
    if (action === "/tasks/execute") {

      body.task = config.data;
    }


    // Redirect this request to the demo API
    config.url = "/demo/call";

    config.method = "post";

    config.data = body;
  }


  // ----------------------------------------------------------
  // OPERATOR MODE
  // ----------------------------------------------------------

  else if (
    operatorKey &&
    (
      path.startsWith("/control/") ||
      path === "/tasks/execute" ||
      (
        config.method === "post" &&
        path.startsWith("/attacks/")
      )
    )
  ) {

    // Attach the private operator key only to protected routes
    config.headers["x-operator-key"] = operatorKey;
  }


  // Continue the request
  return config;
});


// ============================================================
// DEMO EXPIRATION HANDLING
// ============================================================

api.interceptors.response.use(

  // Return successful responses normally
  (response) => response,

  // Handle failed responses
  (error) => {

    // Automatically exit an expired demo session
    if (
      token &&
      error.response?.status === 410
    ) {

      // Clear the expired session
      token = "";

      // Notify App.jsx that the session has expired
      window.dispatchEvent(
        new Event("trustmesh-demo-expired")
      );
    }

    // Forward the error to the requesting component
    return Promise.reject(error);
  }
);


// ============================================================
// USER-FRIENDLY ERROR HANDLING
// ============================================================

export function getError(error) {

  // Read the FastAPI error response
  const detail = error.response?.data?.detail;


  // Handle normal backend error messages
  if (typeof detail === "string") {
    return detail;
  }


  // Handle request validation errors
  if (Array.isArray(detail)) {

    return detail
      .map((item) => item.msg)
      .join(", ");
  }


  // Handle server timeouts
  if (error.code === "ECONNABORTED") {

    return (
      "The request timed out. " +
      "Please check the current status."
    );
  }


  // Handle network connection failures
  return "Unable to connect to the backend.";
}


// Export the shared API instance
export default api;