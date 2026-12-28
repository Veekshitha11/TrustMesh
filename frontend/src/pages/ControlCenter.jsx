import { useEffect, useState } from "react";

import api, { getError } from "../services/api";

export default function ControlCenter({ authorized }) {
  const [agents, setAgents] = useState([]);
  const [history, setHistory] = useState([]);
  const [task, setTask] = useState({});
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  // Load current supervision information
  async function refresh() {
    if (!authorized) return;

    try {
      const [profiles, logs, current] = await Promise.all([
        api.get("/agents"),
        api.get("/control/history"),
        api.get("/control/status"),
      ]);

      setAgents(profiles.data);
      setHistory(logs.data);
      setTask(current.data);
    } catch (err) {
      setError(getError(err));
    }
  }

  useEffect(() => {
    refresh();

    const timer = setInterval(refresh, 2000);

    return () => clearInterval(timer);
  }, [authorized]);

  // Manually suspend or restore an individual agent
  async function manageAgent(id, action) {
    if (reason.trim().length < 5) {
      setError("Enter a reason containing at least five characters.");
      return;
    }

    try {
      setError("");
      setMessage("");

      const response = await api.post(
        `/control/agents/${id}/${action}`,
        { reason: reason.trim() }
      );

      setMessage(response.data.message);
      setReason("");

      await refresh();
    } catch (err) {
      setError(getError(err));
    }
  }

  // Request an emergency stop
  async function emergencyStop() {
    try {
      const response = await api.post("/control/stop");

      setMessage(response.data.message);

      await refresh();
    } catch (err) {
      setError(getError(err));
    }
  }

  if (!authorized) {
    return (
      <div className="warning">
        Enter your operator key in the top navigation to access
        human controls.
      </div>
    );
  }

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Control center</h1>
          <p>Supervise agents and manage network access.</p>
        </div>
      </div>

      {error && <div className="error">{error}</div>}

      {message && <div className="notice">{message}</div>}

      {/* Emergency supervision controls */}
      <section className="card emergency">
        <div>
          <h2>Emergency stop</h2>
          <p>Current task status · {task.status || "Idle"}</p>
        </div>

        <button
          className="btn danger-btn"
          disabled={
            !["Running", "Paused"].includes(task.status)
          }
          onClick={emergencyStop}
        >
          Stop execution
        </button>
      </section>

      {/* Agent suspension and restoration */}
      <section className="card">
        <h2>Agent management</h2>

        <p className="muted">
          Agents below 30 reputation points are automatically
          quarantined.
        </p>

        <input
          value={reason}
          maxLength={500}
          onChange={(e) => setReason(e.target.value)}
          placeholder="Enter a reason for intervention"
        />

        {agents.map((agent) => (
          <div className="data-row" key={agent.id}>
            <div>
              <strong>{agent.name}</strong>

              <p>
                {agent.status} · Trust {agent.reputation}/100
              </p>
            </div>

            {agent.status === "active" ? (
              <button
                className="btn danger-btn"
                onClick={() => manageAgent(agent.id, "suspend")}
              >
                Suspend
              </button>
            ) : (
              <button
                className="btn secondary"
                disabled={agent.reputation < 30}
                onClick={() => manageAgent(agent.id, "restore")}
              >
                {agent.reputation < 30
                  ? "Quarantined"
                  : "Restore"}
              </button>
            )}
          </div>
        ))}
      </section>

      {/* Persistent administrative audit history */}
      <section className="card">
        <h2>Intervention history</h2>

        {history.length === 0 && (
          <p className="empty">No interventions recorded.</p>
        )}

        {history.map((item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>
                {item.action.replaceAll("_", " ")}
              </strong>

              <p>{item.reason}</p>
              <p>{item.performed_by}</p>
            </div>

            <small>{item.created_at}</small>
          </div>
        ))}
      </section>
    </div>
  );
}