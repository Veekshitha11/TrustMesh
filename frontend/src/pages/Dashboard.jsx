import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  Bot,
  Activity,
  ShieldCheck,
  CheckCircle,
  ArrowRight,
} from "lucide-react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

import api, { getError } from "../services/api";
import StatCard from "../components/StatCard";

export default function Dashboard() {
  // Store dashboard information received from FastAPI
  const [stats, setStats] = useState({});
  const [agents, setAgents] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [security, setSecurity] = useState({});
  const [error, setError] = useState("");

  useEffect(() => {
    // Retrieve dashboard information from multiple endpoints
    async function loadData() {
      try {
        const [summary, profiles, history, attacks] =
          await Promise.all([
            api.get("/dashboard/stats"),
            api.get("/agents"),
            api.get("/tasks?limit=5"),
            api.get("/attacks/stats"),
          ]);

        setStats(summary.data);
        setAgents(profiles.data);
        setTasks(history.data);
        setSecurity(attacks.data);

        setError("");
      } catch (err) {
        setError(getError(err));
      }
    }

    loadData();

    // Refresh dashboard statistics every five seconds
    const timer = setInterval(loadData, 5000);

    return () => clearInterval(timer);
  }, []);

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>Network overview</h1>
          <p>Monitor agent performance and network security.</p>
        </div>

        <Link to="/playground" className="btn primary">
          Run a task <ArrowRight size={17} />
        </Link>
      </div>

      {error && <div className="error">{error}</div>}

      {/* Live statistics */}
      <div className="stats-grid">
        <StatCard
          title="Active agents"
          value={stats.active_agents}
          icon={Bot}
        />

        <StatCard
          title="Total tasks"
          value={stats.total_tasks}
          icon={Activity}
          color="#22d3ee"
        />

        <StatCard
          title="Success rate"
          value={
            stats.success_rate !== undefined
              ? `${stats.success_rate}%`
              : "—"
          }
          icon={CheckCircle}
          color="#34d399"
        />

        <StatCard
          title="Average trust"
          value={stats.average_reputation}
          icon={ShieldCheck}
          color="#fbbf24"
        />
      </div>

      <div className="two-grid">
        {/* Interactive reputation graph */}
        <section className="card">
          <h2>Agent reputation</h2>

          <p className="muted">
            Current trust scores out of 100
          </p>

          <div className="chart">
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={agents}>
                <CartesianGrid
                  stroke="#24314a"
                  vertical={false}
                />

                <XAxis
                  dataKey="name"
                  stroke="#94a3b8"
                />

                <YAxis
                  domain={[0, 100]}
                  stroke="#94a3b8"
                />

                <Tooltip
                  contentStyle={{
                    background: "#111b2e",
                    border: "1px solid #334155",
                    borderRadius: "10px",
                  }}
                  cursor={{ fill: "#ffffff08" }}
                />

                <Bar
                  dataKey="reputation"
                  fill="#818cf8"
                  radius={[8, 8, 0, 0]}
                  maxBarSize={65}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        {/* Security simulation summary */}
        <section className="card">
          <h2>Security overview</h2>

          <p className="muted">
            Results from executed security simulations
          </p>

          <div className="security-number">
            {security.total_simulations
              ? `${security.defense_rate}%`
              : "—"}
          </div>

          <p>Defense test pass rate</p>

          <div className="data-row">
            <span>Simulations</span>
            <strong>{security.total_simulations ?? 0}</strong>
          </div>

          <div className="data-row">
            <span>Blocked</span>
            <strong className="green">
              {security.blocked_attacks ?? 0}
            </strong>
          </div>

          <div className="data-row">
            <span>Failed defenses</span>
            <strong className="red">
              {security.failed_defenses ?? 0}
            </strong>
          </div>

          <Link className="text-link" to="/attacks">
            Open attack simulator →
          </Link>
        </section>
      </div>

      {/* Display recent task executions */}
      <section className="card">
        <div className="section-heading">
          <h2>Recent tasks</h2>

          <Link to="/history" className="text-link">
            View all →
          </Link>
        </div>

        {tasks.length === 0 && (
          <p className="empty">
            No tasks yet. Run your first analysis.
          </p>
        )}

        {tasks.map((task) => (
          <div className="data-row" key={task.task_id}>
            <div>
              <strong>
                Task #{task.task_id.slice(0, 8)}
              </strong>

              <p className="muted">
                {new Date(task.completed_at).toLocaleString()}
              </p>
            </div>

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
        ))}
      </section>
    </div>
  );
}