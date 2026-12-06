import { titleCase } from '../../utils/format';

// The /admin/stats and /reports/summary endpoints return free-form JSON.
// This shows every number or text value as a small card (one level of nesting is flattened).
function flatten(obj, prefix = '') {
  return Object.entries(obj || {}).flatMap(([k, v]) => {
    const key = prefix ? `${prefix} ${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) return flatten(v, key);
    if (Array.isArray(v)) return [];
    return [[key, v]];
  });
}

export default function KeyValueStats({ data }) {
  const rows = flatten(data);
  if (!rows.length) return <p className="muted">No data yet.</p>;
  return (
    <div className="stat-grid">
      {rows.map(([k, v]) => (
        <div className="stat-card" key={k}>
          <div className="stat-top"><span>{titleCase(k.replace(/_/g, ' '))}</span></div>
          <strong>{typeof v === 'number' ? v.toLocaleString('en-IN', { maximumFractionDigits: 2 }) : String(v)}</strong>
        </div>
      ))}
    </div>
  );
}
