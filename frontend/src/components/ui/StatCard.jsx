export function StatGrid({ children }) {
  return <div className="stat-grid">{children}</div>;
}

export function StatCard({ label, value, note, icon: Icon }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <span className="stat-icon"><Icon /></span>
      </div>
      <strong>{value}</strong>
      <small className="positive">{note}</small>
    </div>
  );
}
