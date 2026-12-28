// ============================================================
// TRUSTMESH - MAIN REACT APPLICATION
// ============================================================

import { useEffect, useState } from "react";

import {
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import {
  Menu,
  KeyRound,
  Lock,
  PlayCircle,
  LogOut,
  Info,
} from "lucide-react";


// ============================================================
// APPLICATION COMPONENTS
// ============================================================

import Sidebar from "./components/Sidebar";


// ============================================================
// APPLICATION PAGES
// ============================================================

import Dashboard from "./pages/Dashboard";
import Agents from "./pages/Agents";
import Playground from "./pages/Playground";
import AttackSimulator from "./pages/AttackSimulator";
import ControlCenter from "./pages/ControlCenter";
import TaskHistory from "./pages/TaskHistory";


// ============================================================
// API AND AUTHENTICATION UTILITIES
// ============================================================

import api, {
  setOperatorKey,
  startDemo,
  endDemo,
  getError,
} from "./services/api";


// ============================================================
// MAIN APPLICATION
// ============================================================

export default function App() {

  // Control mobile sidebar visibility
  const [open, setOpen] = useState(false);

  // Track backend connection status
  const [online, setOnline] = useState(false);

  // Track initial backend connection attempt
  const [checking, setChecking] = useState(true);

  // Track authenticated operator access
  const [authorized, setAuthorized] = useState(false);

  // Track temporary demonstration access
  const [demo, setDemo] = useState(false);

  // Track demo initialization
  const [demoLoading, setDemoLoading] = useState(false);

  // Control operator login dialog
  const [showLogin, setShowLogin] = useState(false);

  // Store the operator key temporarily
  const [key, setKey] = useState("");

  // Store application errors
  const [error, setError] = useState("");

  // Track operator login requests
  const [loginLoading, setLoginLoading] = useState(false);


  // ==========================================================
  // BACKEND CONNECTION MONITORING
  // ==========================================================

  useEffect(() => {

    // Prevent state updates after unmounting
    let mounted = true;

    // Prevent overlapping health checks
    let pending = false;


    async function checkBackend() {

      if (pending) return;

      pending = true;

      try {

        // Check the FastAPI health endpoint
        const response = await api.get("/health");

        if (mounted) {

          setOnline(
            response.data.status === "online"
          );
        }

      } catch {

        // Mark the backend unavailable after a failed request
        if (mounted) {
          setOnline(false);
        }

      } finally {

        pending = false;

        if (mounted) {
          setChecking(false);
        }
      }
    }


    // Check the backend immediately
    checkBackend();

    // Continue monitoring backend availability
    const timer = setInterval(
      checkBackend,
      10000
    );


    // Remove the timer when the component unmounts
    return () => {

      mounted = false;

      clearInterval(timer);
    };

  }, []);


  // ==========================================================
  // AUTOMATIC DEMO EXPIRATION
  // ==========================================================

  useEffect(() => {

    // Return to public mode when the demo expires
    function handleExpiration() {

      setDemo(false);

      setAuthorized(false);

      setOperatorKey("");

      setError(
        "Your demo session has expired. " +
        "Click Try Demo to start another session."
      );
    }


    // Listen for session expiration from the API service
    window.addEventListener(
      "trustmesh-demo-expired",
      handleExpiration
    );


    // Remove the event listener during cleanup
    return () => {

      window.removeEventListener(
        "trustmesh-demo-expired",
        handleExpiration
      );
    };

  }, []);


  // ==========================================================
  // START DEMO MODE
  // ==========================================================

  async function enterDemo() {

    // Prevent duplicate session creation
    if (demoLoading) return;

    setDemoLoading(true);

    setError("");


    try {

      // Create an isolated demo environment
      await startDemo();

      // Enable demonstration access
      setDemo(true);

      // Ensure operator access is disabled
      setAuthorized(false);

      // Clear any previously entered credentials
      setKey("");

      setShowLogin(false);

    } catch (err) {

      // Display an appropriate initialization error
      setError(getError(err));

    } finally {

      setDemoLoading(false);
    }
  }


  // ==========================================================
  // EXIT DEMO MODE
  // ==========================================================

  function leaveDemo() {

    // Request cleanup of temporary demo data
    endDemo();

    // Return the application to public view
    setDemo(false);

    setAuthorized(false);

    setOperatorKey("");

    setError("");
  }


  // ==========================================================
  // OPERATOR LOGIN
  // ==========================================================

  async function login(event) {

    // Prevent the browser from refreshing
    event.preventDefault();

    // Prevent repeated login requests
    if (loginLoading) return;

    setLoginLoading(true);

    setError("");


    // Temporarily attach the supplied operator key
    setOperatorKey(key);


    try {

      // Validate credentials using a protected endpoint
      await api.get("/control/status");

      // Enable full operator access
      setAuthorized(true);

      // Ensure demo mode is disabled
      setDemo(false);

      // Close the authentication dialog
      setShowLogin(false);

      // Clear the input field
      setKey("");

    } catch (err) {

      // Remove invalid credentials
      setOperatorKey("");

      setAuthorized(false);

      setError(getError(err));

    } finally {

      setLoginLoading(false);
    }
  }


  // ==========================================================
  // OPERATOR LOGOUT
  // ==========================================================

  function logout() {

    // Remove operator credentials from memory
    setOperatorKey("");

    setAuthorized(false);

    setKey("");

    setError("");
  }


  // ==========================================================
  // CURRENT ACCESS MODE
  // ==========================================================

  // Both operators and demo users can execute tasks.
  // Demo users only control their isolated task environment.
  const canExecute = authorized || demo;


  // Recreate pages whenever the access mode changes.
  // This prevents old dashboard data from remaining visible.
  const currentMode = demo
    ? "demo"
    : authorized
      ? "operator"
      : "public";


  return (

    <div className="app">

      {/* ================================================
          SIDEBAR NAVIGATION
      ================================================ */}

      <Sidebar
        open={open}
        close={() => setOpen(false)}
        demo={demo}
        authorized={authorized}
      />


      {/* Mobile sidebar background overlay */}
      {open && (

        <div
          className="overlay mobile"
          onClick={() => setOpen(false)}
        />

      )}


      {/* ================================================
          MAIN APPLICATION CONTENT
      ================================================ */}

      <main className="main">


        {/* ==============================================
            TOP NAVIGATION BAR
        ============================================== */}

        <header
          className="topbar"
          style={{
            flexWrap: "wrap",
            paddingTop: "12px",
            paddingBottom: "12px",
          }}
        >

          {/* Mobile menu button */}
          <button
            className="icon-btn mobile"
            onClick={() => setOpen(true)}
            aria-label="Open sidebar"
          >

            <Menu />

          </button>


          {/* Backend availability indicator */}
          <div className="connection">

            <span
              className={
                "dot " +
                (online ? "" : "offline")
              }
            />

            {checking
              ? "Connecting..."
              : online
                ? "Backend online"
                : "Backend offline"}

          </div>


          {/* Demo and operator access buttons */}
          <div
            className="button-row"
            style={{
              display: "flex",
              gap: "12px",
              flexWrap: "wrap",
              alignItems: "center",
            }}
          >


            {/* ==========================================
                START OR EXIT DEMO
            ========================================== */}

            {!authorized && (

              <button
                className={
                  demo
                    ? "btn secondary"
                    : "btn primary"
                }

                disabled={demoLoading}

                onClick={
                  demo
                    ? leaveDemo
                    : enterDemo
                }
              >

                {demo ? (

                  <LogOut size={17} />

                ) : (

                  <PlayCircle size={17} />

                )}

                {demoLoading
                  ? "Starting demo..."
                  : demo
                    ? "Exit Demo"
                    : "Try Demo"}

              </button>

            )}


            {/* ==========================================
                OPERATOR ACCESS
            ========================================== */}

            {!demo && (

              <button
                className="btn secondary"

                disabled={demoLoading}

                onClick={() => {

                  if (authorized) {

                    logout();

                  } else {

                    setError("");

                    setShowLogin(true);
                  }
                }}
              >

                {authorized ? (

                  <Lock size={16} />

                ) : (

                  <KeyRound size={16} />

                )}

                {authorized
                  ? "Lock operator"
                  : "Operator access"}

              </button>

            )}

          </div>

        </header>


        {/* ==============================================
            BACKEND CONNECTION WARNING
        ============================================== */}

        {!checking && !online && (

          <div className="error">

            Backend temporarily unavailable.
            The server may be starting.
            Please try again shortly.

          </div>

        )}


        {/* ==============================================
            PUBLIC MODE INFORMATION
        ============================================== */}

        {!demo && !authorized && (

          <div
            style={{
              display: "flex",
              alignItems: "flex-start",
              gap: "12px",
              padding: "16px 20px",
              marginBottom: "24px",
              borderRadius: "12px",
              background: "rgba(99, 102, 241, 0.08)",
              border: "1px solid rgba(129, 140, 248, 0.25)",
              color: "#c7d2fe",
              fontSize: "14px",
              lineHeight: "1.7",
            }}
          >

            <Info
              size={20}
              style={{
                flexShrink: 0,
                marginTop: "2px",
              }}
            />

            <div>

              <strong>
                Explore TrustMesh
              </strong>

              <div>
                Click Try Demo to execute collaborative
                tasks, explore agent reputation and run
                security simulations without an operator key.
              </div>

            </div>

          </div>

        )}


        {/* ==============================================
            ACTIVE DEMO INFORMATION
        ============================================== */}

        {demo && (

          <div
            style={{
              display: "flex",
              alignItems: "flex-start",
              gap: "12px",
              padding: "16px 20px",
              marginBottom: "24px",
              borderRadius: "12px",
              background: "rgba(16, 185, 129, 0.08)",
              border: "1px solid rgba(16, 185, 129, 0.3)",
              color: "#a7f3d0",
              fontSize: "14px",
              lineHeight: "1.7",
            }}
          >

            <PlayCircle
              size={20}

              style={{
                flexShrink: 0,
                marginTop: "2px",
              }}
            />

            <div>

              <strong>
                Demo Mode Active
              </strong>

              <div>
                Explore the Playground and Attack Simulator
                using synthetic data. Your session lasts
                10 minutes and uses local recommendations.
                Demo activity is separate from the main network.
              </div>

            </div>

          </div>

        )}


        {/* ==============================================
            GENERAL ERROR MESSAGE
        ============================================== */}

        {error && !showLogin && (

          <div className="error">

            {error}

          </div>

        )}


        {/* ==============================================
            APPLICATION ROUTES
        ============================================== */}

        <Routes key={currentMode}>


          {/* Dashboard overview */}
          <Route
            path="/"
            element={<Dashboard />}
          />


          {/* Agent network */}
          <Route
            path="/agents"
            element={<Agents />}
          />


          {/* Collaborative task execution */}
          <Route
            path="/playground"

            element={

              <Playground
                authorized={canExecute}
              />

            }
          />


          {/* Security simulation page */}
          <Route
            path="/attacks"

            element={<AttackSimulator />}
          />


          {/* Full administrative controls are operator-only */}
          <Route
            path="/control"

            element={

              demo ? (

                <Navigate
                  to="/playground"
                  replace
                />

              ) : (

                <ControlCenter
                  authorized={authorized}
                />

              )
            }
          />


          {/* Task execution history */}
          <Route
            path="/history"

            element={<TaskHistory />}
          />


          {/* Redirect unknown routes to the dashboard */}
          <Route
            path="*"

            element={
              <Navigate
                to="/"
                replace
              />
            }
          />

        </Routes>

      </main>


      {/* ================================================
          OPERATOR AUTHENTICATION DIALOG
      ================================================ */}

      {showLogin && (

        <div className="modal-overlay">

          <form
            className="card modal"
            onSubmit={login}
          >

            <KeyRound
              size={32}
              color="#818cf8"
            />

            <h2>
              Operator access
            </h2>

            <p>
              Enter your private operator key to access
              administrative controls and the main network.
            </p>


            {/* Password field hides the operator key */}
            <input
              type="password"
              placeholder="Operator key"
              value={key}
              autoComplete="off"

              onChange={(event) => {

                setKey(event.target.value);
              }}

              required
            />


            {/* Display authentication errors */}
            {error && (

              <div className="error">
                {error}
              </div>

            )}


            <div className="button-row">


              {/* Cancel authentication */}
              <button
                type="button"
                className="btn secondary"

                disabled={loginLoading}

                onClick={() => {

                  setShowLogin(false);

                  setKey("");

                  setError("");
                }}
              >

                Cancel

              </button>


              {/* Submit operator credentials */}
              <button
                type="submit"
                className="btn primary"

                disabled={loginLoading}
              >

                {loginLoading
                  ? "Verifying..."
                  : "Unlock"}

              </button>

            </div>

          </form>

        </div>

      )}

    </div>
  );
}