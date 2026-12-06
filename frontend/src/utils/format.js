export const inr = (n) => '₹' + Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 });
export const kwh = (n) => `${Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 1 })} kWh`;
export const capacityLabel = (kw) => (Number(kw) >= 1000 ? `${+(kw / 1000).toFixed(2)} MW` : `${Number(kw)} kW`);
export const titleCase = (s = '') => s.charAt(0).toUpperCase() + s.slice(1);
export const initials = (name = '') =>
  name.split(' ').filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join('') || '?';

// 'YYYY-MM-DD' for <input type="date">
export const isoDate = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
export const addMonths = (d, n) => { const x = new Date(d); x.setMonth(x.getMonth() + n); return x; };
// The backend returns timestamps like "2026-12-03T06:00:00" WITHOUT a timezone, but they are UTC.
// new Date() would read them as local time (wrong by 5.5 hours in India), so mark them as UTC first.
export const parseApiDate = (s) => {
  if (s instanceof Date) return s;
  const text = String(s);
  const hasTime = text.includes('T');
  const hasZone = /(Z|[+-]\d{2}:?\d{2})$/i.test(text);
  return new Date(hasTime && !hasZone ? `${text}Z` : text);
};
export const formatDate = (s) =>
  s ? parseApiDate(s).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '—';
export const formatDateTime = (s) =>
  s ? parseApiDate(s).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '—';

// Read a submitted <form> into a plain object using each input's `name` attribute.
export const readForm = (event) => Object.fromEntries(new FormData(event.currentTarget));

// Optional text fields: send null instead of an empty string (backend validates formats)
export const orNull = (v) => (v === undefined || String(v).trim() === '' ? null : String(v).trim());

// Download rows (array of arrays) as a CSV file that opens in Excel.
export function downloadCsv(filename, rows) {
  const escape = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const csv = '\ufeff' + rows.map((r) => r.map(escape).join(',')).join('\r\n');
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
