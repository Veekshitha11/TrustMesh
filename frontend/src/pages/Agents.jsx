import { useEffect, useState } from "react";
import { Bot, ShieldCheck } from "lucide-react";

import api, { getError } from "../services/api";

export default function Agents() {
  // Store agent profiles and selected reputation history
  const [agents, setAgents] = useState([]);
  const [history, setHistory] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    // Retrieve registered agent profiles
    async function loadAgents() {
      try {
        const response = await api.get("/agents");

        setAgents(response.data);
        setError("");
      } catch (err) {
        setError(getError(err));
      }
    }

    loadAgents();

    const timer = setInterval(loadAgents, 5000);

    return () => clearInterval(timer);
  }, []);

  // Retrieve reputation changes for an individual agent
  async function viewHistory(id) {
    try {
      const response = await api.get(
        `/agents/${id}/reputation`
      );

      setHistory(response.data);
    } catch (err) {
      setError(getError(err));
    }
  }

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Agent network</h1>
          <p>Explore identities, capabilities and trust scores.</p>
        </div>
      </div>

      {error && <div className="error">{error}</div>}

      {/* Display one card for each registered agent */}
      <div className="three-grid">
        {agents.map((agent) => (
          <section className="card agent-card" key={agent.id}>
            <div className="section-heading">
              <div className={`avatar ${agent.name}`}>
                <Bot size={32} />
              </div>

              <span
                className={`badge ${
                  agent.status === "active"
                    ? "success"
                    : "danger"
                }`}
              >
                {agent.status}
              </span>
            </div>

            <h2 className="agent-name">
              {agent.name}

              {agent.verified && (
                <ShieldCheck size={19} color="#22d3ee" />
              )}
            </h2>

            <p>{agent.role}</p>

            <div className="data-row">
              <span>Owner</span>
              <strong>{agent.owner}</strong>
            </div>

            <div className="data-row">
              <span>Identity</span>

              <strong className={agent.verified ? "green" : "red"}>
                {agent.verified ? "Verified" : "Unverified"}
              </strong>
            </div>

            <div className="data-row">
              <span>Trust score</span>
              <strong>{agent.reputation}/100</strong>
            </div>

            {/* Visual trust score indicator */}
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{
                  width: `${agent.reputation}%`,
                  background:
                    agent.reputation < 30
                      ? "#ef4444"
                      : "#6366f1",
                }}
              />
            </div>

            <h3>Capabilities</h3>

            <div className="tags">
              {agent.capabilities.map((skill) => (
                <span className="tag" key={skill}>
                  {skill.replaceAll("_", " ")}
                </span>
              ))}
            </div>

            <details>
              <summary>Permissions and identity</summary>

              {agent.permissions.map((permission) => (
                <p key={permission}>
                  • {permission.replaceAll("_", " ")}
                </p>
              ))}

              <h3>Agent ID</h3>
              <p className="code-text">{agent.id}</p>

              <h3>Public key</h3>
              <p className="code-text">{agent.public_key}</p>
            </details>

            <button
              className="btn secondary full"
              onClick={() => viewHistory(agent.id)}
            >
              View reputation history
            </button>
          </section>
        ))}
      </div>

      {/* Display selected agent's reputation history */}
      {history && (
        <section className="card">
          <h2>{history.agent_name} — Trust history</h2>

          {history.history.length === 0 && (
            <p className="empty">
              No reputation changes recorded.
            </p>
          )}

          {history.history.map((item) => (
            <div className="data-row" key={item.id}>
              <div>
                <strong>{item.reason}</strong>
                <p>{item.created_at}</p>
              </div>

              <strong
                className={
                  item.score_change >= 0 ? "green" : "red"
                }
              >
                {item.previous_score} → {item.new_score}
              </strong>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}