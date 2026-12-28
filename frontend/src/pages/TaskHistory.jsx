import { useEffect, useState } from "react";

import api, { getError } from "../services/api";

export default function TaskHistory() {
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("All");
  const [offset, setOffset] = useState(0);

  useEffect(() => {
    // Retrieve previous tasks from SQLite through FastAPI
    async function loadHistory() {
      try {
        const response = await api.get(
          `/tasks?limit=20&offset=${offset}`
        );

        setTasks(response.data);
        setError("");
      } catch (err) {
        setError(getError(err));
      }
    }

    loadHistory();
  }, [offset]);

  // Filter the current page by task status
  const filtered = tasks.filter(
    (task) => filter === "All" || task.status === filter
  );

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Task history</h1>

          <p>Inspect previous executions and verification outcomes.</p>
        </div>

        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option>All</option>
          <option>Completed</option>
          <option>Rejected</option>
        </select>
      </div>

      {error && <div className="error">{error}</div>}

      {filtered.length === 0 && (
        <div className="card empty">
          No matching tasks on this page.
        </div>
      )}

      {filtered.map((task) => (
        <section className="card" key={task.task_id}>
          <div className="section-heading">
            <h2>Task #{task.task_id.slice(0, 8)}</h2>

            <span
              className={`badge ${
                task.status === "Completed"
                  ? "success"
                  : "danger"
              }`}
            >
              {task.status}
            </span>
          </div>

          <p className="muted">
            {new Date(task.completed_at).toLocaleString()}
          </p>

          <div className="data-row">
            <span>Dataset</span>

            <strong>{task.input_data.length} records</strong>
          </div>

          <div className="data-row">
            <span>Total revenue</span>

            <strong>
              ₹{task.analysis.total_revenue.toLocaleString("en-IN")}
            </strong>
          </div>

          <div className="data-row">
            <span>Execution time</span>

            <strong>{task.execution_time_ms} ms</strong>
          </div>

          <div className="tags">
            {Object.values(task.agents_involved).map((name) => (
              <span className="tag" key={name}>
                {name}
              </span>
            ))}
          </div>

          <details>
            <summary>View execution details</summary>

            <h3>Input dataset</h3>
            <p>{task.input_data.join(", ")}</p>

            <h3>Report</h3>

            <p>
              {task.report?.summary ||
                "Report rejected during verification."}
            </p>

            <h3>Recommendation</h3>

            <p className="pre-line">
              {task.report?.recommendation || "Unavailable"}
            </p>

            <h3>Verification</h3>

            <p>{task.verification.message}</p>

            <h3>Reputation</h3>

            <p>{task.reputation?.message}</p>

            <h3>Activity logs</h3>

            {task.activity_logs.map((log, index) => (
              <div className="log" key={index}>
                <strong>{log.agent}</strong>
                <p>{log.action}</p>
              </div>
            ))}
          </details>
        </section>
      ))}

      {/* Support navigation through older records */}
      <div className="button-row">
        <button
          className="btn secondary"
          disabled={offset === 0}
          onClick={() => setOffset(offset - 20)}
        >
          Previous
        </button>

        <button
          className="btn secondary"
          disabled={tasks.length < 20}
          onClick={() => setOffset(offset + 20)}
        >
          Next
        </button>
      </div>
    </div>
  );
}