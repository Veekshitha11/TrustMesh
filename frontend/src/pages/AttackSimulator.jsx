import { useEffect, useState } from "react";

import {
  Fingerprint,
  Users,
  FileWarning,
  ShieldAlert,
} from "lucide-react";

import api, { getError } from "../services/api";

// Define the three required security simulations
const attacks = [
  {
    id: "impersonation",
    name: "Impersonation",
    agent: "Phantom",
    icon: Fingerprint,
    description:
      "Test whether a mismatched digital signature is rejected.",
  },
  {
    id: "fake-reviews",
    name: "Fake Reviews",
    agent: "Sybil",
    icon: Users,
    description:
      "Test whether synthetic reviews can inflate agent reputation.",
  },
  {
    id: "bad-work",
    name: "Bad Work",
    agent: "Rogue",
    icon: FileWarning,
    description:
      "Test whether an incorrect financial report is detected.",
  },
];

export default function AttackSimulator() {
  const [results, setResults] = useState({});
  const [history, setHistory] = useState([]);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  // Retrieve previously executed simulations
  async function loadHistory() {
    try {
      const response = await api.get("/attacks/history");

      setHistory(response.data);
    } catch (err) {
      setError(getError(err));
    }
  }

  useEffect(() => {
    loadHistory();
  }, []);

  // Execute an individual simulation or all three
  async function simulate(id) {
    setBusy(id);
    setError("");

    try {
      const response = await api.post(`/attacks/${id}`);

      if (id === "run-all") {
        const updated = {};

        response.data.results.forEach((result) => {
          updated[result.attack_type] = result;
        });

        setResults(updated);
      } else {
        const result = response.data;

        setResults((previous) => ({
          ...previous,
          [result.attack_type]: result,
        }));
      }

      await loadHistory();
    } catch (err) {
      setError(getError(err));
    } finally {
      setBusy("");
    }
  }

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Attack simulator</h1>

          <p>Evaluate network defenses using isolated test agents.</p>
        </div>

        <button
          className="btn primary"
          disabled={Boolean(busy)}
          onClick={() => simulate("run-all")}
        >
          <ShieldAlert size={18} />

          {busy === "run-all" ? "Testing..." : "Run all tests"}
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="three-grid">
        {attacks.map((attack) => {
          const Icon = attack.icon;
          const result = results[attack.name];

          return (
            <section className="card attack-card" key={attack.id}>
              <div className="attack-icon">
                <Icon size={28} />
              </div>

              <h2>{attack.name}</h2>

              <p className="muted">
                Test agent · {attack.agent}
              </p>

              <p>{attack.description}</p>

              {result && (
                <div className="attack-result">
                  <span
                    className={`badge ${
                      result.blocked ? "success" : "danger"
                    }`}
                  >
                    {result.blocked
                      ? "Defense passed"
                      : "Defense failed"}
                  </span>

                  <h3>Defense mechanism</h3>
                  <p>{result.defense}</p>

                  <h3>Outcome</h3>
                  <p>{result.message}</p>

                  <div className="data-row">
                    <span>Reputation</span>

                    <strong>
                      {result.previous_reputation}
                      {" → "}
                      {result.new_reputation}
                    </strong>
                  </div>

                  <details>
                    <summary>View evidence</summary>

                    <pre>
                      {JSON.stringify(result.details, null, 2)}
                    </pre>
                  </details>
                </div>
              )}

              <button
                className="btn secondary full"
                disabled={Boolean(busy)}
                onClick={() => simulate(attack.id)}
              >
                {busy === attack.id
                  ? "Running..."
                  : "Run simulation"}
              </button>
            </section>
          );
        })}
      </div>

      {/* Show the simulation history stored in SQLite */}
      <section className="card">
        <h2>Security event history</h2>

        {history.length === 0 && (
          <p className="empty">No simulations executed yet.</p>
        )}

        {history.map((attack) => (
          <div className="data-row" key={attack.attack_id}>
            <div>
              <strong>{attack.attack_type}</strong>

              <p>
                {attack.attacker} ·{" "}
                {new Date(attack.created_at).toLocaleString()}
              </p>
            </div>

            <span
              className={`badge ${
                attack.blocked ? "success" : "danger"
              }`}
            >
              {attack.blocked ? "Passed" : "Failed"}
            </span>
          </div>
        ))}
      </section>
    </div>
  );
}