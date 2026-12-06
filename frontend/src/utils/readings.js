// The readings endpoint returns the OLDEST rows first. We ask for the last week (start=...) and keep the newest `limit` rows.
export const readingsSince = (days = 7) => new Date(Date.now() - days * 24 * 3600 * 1000).toISOString();

export function latestReadings(rows, limit) {
  return rows
    .slice()
    .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
    .slice(-limit);
}
