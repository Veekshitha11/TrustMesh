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
} from "lucide-react";

// Import page components
import Sidebar from "./components/Sidebar";
import Dashboard from "./pages/Dashboard";
import Agents from "./pages/Agents";
import Playground from "./pages/Playground";
import AttackSimulator from "./pages/AttackSimulator";
import ControlCenter from "./pages/ControlCenter";
import TaskHistory from "./pages/TaskHistory";

// Import backend communication utilities
import api, {
  setOperatorKey,
  getError,
} from "./services/api";

export default function App() {
  const [open, setOpen] = useState(false);
  const [online, setOnline] = useState(false);
  const [authorized, setAuthorized] = useState(false);
  const [showLogin, setShowLogin] = useState(false);
  const [key, setKey] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    // Check whether the FastAPI server is reachable
    async function checkBackend() {
      try {
        const response = await api.get("/health");

        setOnline(response.data.status === "online");
      } catch {
        setOnline(false);
      }
    }

    checkBackend();

    const timer = setInterval(checkBackend, 5000);

    return () => clearInterval(timer);
  }, []);

  // Validate the operator key against a protected endpoint
  async function login(event) {
    event.preventDefault();

    setOperatorKey(key);

    try {
      await api.get("/control/status");

      setAuthorized(true);
      setShowLogin(false);
      setKey("");
      setError("");
    } catch (err) {
      setOperatorKey("");
      setAuthorized(false);
      setError(getError(err));
    }
  }

  // Clear operator credentials from browser memory
  function logout() {
    setOperatorKey("");
    setAuthorized(false);
    setKey("");
    setError("");
  }

  return (
    <div className="app">
      <Sidebar
        open={open}
        close={() => setOpen(false)}
      />

      {open && (
        <div
          className="overlay mobile"
          onClick={() => setOpen(false)}
        />
      )}

      <main className="main">
        {/* Persistent top navigation */}
        <header className="topbar">
          <button
            className="icon-btn mobile"
            onClick={() => setOpen(true)}
          >
            <Menu />
          </button>

          <div className="connection">
            <span
              className={`dot ${online ? "" : "offline"}`}
            />

            {online ? "Backend online" : "Backend offline"}
          </div>

          <button
            className="btn secondary"
            onClick={() =>
              authorized ? logout() : setShowLogin(true)
            }
          >
            {authorized ? (
              <Lock size={16} />
            ) : (
              <KeyRound size={16} />
            )}

            {authorized ? "Lock operator" : "Operator access"}
          </button>
        </header>

        {!online && (
          <div className="error">
            Backend unavailable. Check that FastAPI is running
            on port 8000.
          </div>
        )}

        {/* Configure all dashboard routes */}
        <Routes>
          <Route path="/" element={<Dashboard />} />

          <Route path="/agents" element={<Agents />} />

          <Route
            path="/playground"
            element={<Playground key={String(authorized)} authorized={authorized} />}
          />

          <Route
            path="/attacks"
            element={<AttackSimulator />}
          />

          <Route
            path="/control"
            element={<ControlCenter authorized={authorized} />}
          />

          <Route path="/history" element={<TaskHistory />} />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      {/* Operator authentication dialog */}
      {showLogin && (
        <div className="modal-overlay">
          <form className="card modal" onSubmit={login}>
            <KeyRound size={32} color="#818cf8" />

            <h2>Operator access</h2>

            <p>
              Enter your private operator key to supervise tasks.
            </p>

            <input
              type="password"
              placeholder="Operator key"
              value={key}
              autoComplete="off"
              onChange={(e) => setKey(e.target.value)}
              required
            />

            {error && <div className="error">{error}</div>}

            <div className="button-row">
              <button
                type="button"
                className="btn secondary"
                onClick={() => {
                  setShowLogin(false);
                  setKey("");
                  setError("");
                }}
              >
                Cancel
              </button>

              <button type="submit" className="btn primary">
                Unlock
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}