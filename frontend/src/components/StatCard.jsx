// Reusable dashboard statistics component
export default function StatCard({
  title,
  value,
  icon: Icon,
  color = "#818cf8",
}) {
  return (
    <div className="card stat-card">
      <div className="stat-top">
        <span>{title}</span>

        {/* Apply individual colors to each statistic */}
        <div
          className="stat-icon"
          style={{
            color,
            backgroundColor: `${color}20`,
          }}
        >
          <Icon size={21} />
        </div>
      </div>

      <h2>{value ?? "—"}</h2>
    </div>
  );
}