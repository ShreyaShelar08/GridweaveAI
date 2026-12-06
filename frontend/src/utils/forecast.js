import { parseApiDate } from './format';

// GET /ml/forecast/{id} returns { plant_id, model, forecast: [ {timestamp, predicted_kwh, predicted_kwh_p10, predicted_kwh_p90} ] }.
// An older version returned the plain list, so both shapes are accepted.
export function normalizeForecast(body) {
  const rows = Array.isArray(body) ? body : body?.forecast ?? body?.points ?? [];
  return rows.map((r) => ({
    t: parseApiDate(r.timestamp).toLocaleString('en-IN', { weekday: 'short', hour: '2-digit', hour12: false }),
    expected: Number(r.predicted_kwh),
    low: r.predicted_kwh_p10 != null ? Number(r.predicted_kwh_p10) : null,
    high: r.predicted_kwh_p90 != null ? Number(r.predicted_kwh_p90) : null,
  }));
}
