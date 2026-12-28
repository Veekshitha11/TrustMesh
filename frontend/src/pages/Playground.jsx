import { useEffect, useState } from "react";

import {
  Play,
  Pause,
  Square,
  CheckCircle,
} from "lucide-react";

import api, { getError } from "../services/api";

export default function Playground({ authorized }) {
  // Store editable synthetic sales data
  const [sales, setSales] = useState(
    "1200, 1500, 1800, 2100, 2400"
  );

  const [task, setTask] = useState({
    status: "Idle",
    progress: 0,
    logs: [],
  });

  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Determine whether a task is currently active
  const active = [
    "Running",
    "Paused",
    "Stopping",
    "Finalizing",
  ].includes(task.status);

  useEffect(() => {
    if (!authorized) return;

    let mounted = true;

    // Poll the backend for live execution progress
    async function refresh() {
      try {
        const response = await api.get("/control/status");

        if (mounted) setTask(response.data);
      } catch (err) {
        if (mounted) setError(getError(err));
      }
    }

    refresh();

    const timer = setInterval(refresh, 1000);

    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, [authorized]);

  // Validate sales values and submit the task
  async function executeTask() {
    setError("");

    const entries = sales.split(",").map((v) => v.trim());

    // Reject invalid or missing values
    if (
      entries.length < 2 ||
      entries.length > 1000 ||
      entries.some(
        (v) =>
          !/^\d+(\.\d{1,2})?$/.test(v) ||
          Number(v) > 1000000000
      )
    ) {
      setError(
        "Enter 2–1000 non-negative sales values with up to two decimal places."
      );

      return;
    }

    setBusy(true);

    try {
      const response = await api.post("/tasks/execute", {
        sales: entries.map(Number),
      });

      setTask({
        ...response.data,
        progress: 0,
        logs: [],
        result: null,
      });
    } catch (err) {
      setError(getError(err));
    } finally {
      setBusy(false);
    }
  }

  // Send human intervention requests
  async function control(action) {
    try {
      setError("");

      await api.post(`/control/${action}`);

      const response = await api.get("/control/status");

      setTask(response.data);
    } catch (err) {
      setError(getError(err));
    }
  }

  const result = task.result;

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Task playground</h1>
          <p>Run and supervise a multi-agent sales analysis.</p>
        </div>
      </div>

      {!authorized && (
        <div className="warning">
          Enter your operator key in the top navigation to run tasks.
        </div>
      )}

      {error && <div className="error">{error}</div>}

      <div className="two-grid">
        <section className="card">
          <h2>Sales intelligence</h2>

          <p className="muted">
            Enter synthetic daily sales values in INR.
          </p>

          <textarea
            value={sales}
            disabled={active}
            onChange={(e) => setSales(e.target.value)}
            rows={5}
          />

          <button
            className="btn secondary full"
            disabled={active}
            onClick={() => {
              // Generate synthetic sales for a new demonstration
              const values = Array.from(
                { length: 7 },
                () => Math.floor(Math.random() * 9000) + 1000
              );

              setSales(values.join(", "));
            }}
          >
            Generate sample dataset
          </button>

          <button
            className="btn primary full"
            onClick={executeTask}
            disabled={active || busy || !authorized}
          >
            <Play size={17} />
            Execute task
          </button>
        </section>

        <section className="card">
          <div className="section-heading">
            <h2>Live execution</h2>

            <span className="badge purple">{task.status}</span>
          </div>

          <h1 className="progress-number">
            {task.progress ?? 0}%
          </h1>

          <div className="progress-track">
            <div
              className="progress-fill"
              style={{
                width: `${task.progress || 0}%`,
              }}
            />
          </div>

          <h3>{task.current_agent || "System"}</h3>

          <p>{task.current_action || "Waiting for a task"}</p>

          {task.error && (
            <div className="error">{task.error}</div>
          )}

          {/* Human supervision controls */}
          <div className="button-row">
            <button
              className="btn secondary"
              disabled={task.status !== "Running"}
              onClick={() => control("pause")}
            >
              <Pause size={16} />
              Pause
            </button>

            <button
              className="btn secondary"
              disabled={task.status !== "Paused"}
              onClick={() => control("resume")}
            >
              <Play size={16} />
              Resume
            </button>

            <button
              className="btn danger-btn"
              disabled={
                !["Running", "Paused"].includes(task.status)
              }
              onClick={() => control("stop")}
            >
              <Square size={16} />
              Stop
            </button>
          </div>
        </section>
      </div>

      {/* Display actual agent activity */}
      <section className="card">
        <h2>Agent activity</h2>

        {!task.logs?.length && (
          <p className="empty">No activity recorded yet.</p>
        )}

        {task.logs?.map((log, index) => (
          <div className="log" key={index}>
            <CheckCircle size={17} color="#34d399" />

            <div>
              <strong>{log.agent}</strong>
              <p>{log.action}</p>
            </div>

            <small>
              {new Date(log.timestamp).toLocaleTimeString()}
            </small>
          </div>
        ))}
      </section>

      {/* Display the completed analytical report */}
      {result?.report && (
        <section className="card">
          <div className="section-heading">
            <h2>{result.report.title}</h2>

            <span className="badge success">
              Metrics verified
            </span>
          </div>

          <div className="stats-grid report-grid">
            {Object.entries(result.analysis).map(([key, value]) => (
              <div className="metric" key={key}>
                <p>{key.replaceAll("_", " ")}</p>

                <strong>{value ?? "N/A"}</strong>
              </div>
            ))}
          </div>

          <h3>Executive summary</h3>
          <p>{result.report.summary}</p>

          <h3>Recommendations</h3>

          <p className="pre-line">
            {result.report.recommendation}
          </p>

          <span className="tag">
            {result.report.generation_source || "Local Report"}
          </span>

          <h3>Verification</h3>
          <p>{result.verification.message}</p>

          <h3>Reputation updates</h3>

          <p>{result.reputation?.message}</p>

          {result.reputation?.changes?.map((change) => (
            <div className="data-row" key={change.agent_id}>
              <strong>{change.agent_name}</strong>

              <span className={change.change >= 0 ? "green" : "red"}>
                {change.previous_score} → {change.new_score}
              </span>
            </div>
          ))}
        </section>
      )}

      {result?.status === "Rejected" && (
        <section className="card">
          <h2 className="red">Report rejected</h2>

          <pre>
            {JSON.stringify(result.verification, null, 2)}
          </pre>
        </section>
      )}
    </div>
  );
}