import { readingsApi } from '../services/endpoints';
import { parseApiDate } from '../utils/format';
import { latestReadings, readingsSince } from '../utils/readings';
import { useResource } from './useResource';

const GAP_MS = 2.5 * 3600 * 1000; // more than 2.5 hours between two readings = data is missing

// Latest meter readings of one plant, oldest first, shaped for the chart.
// Where readings are missing a blank point is inserted so the line breaks instead of joining across the gap.
export function usePlantReadings(plantId, limit = 48) {
  return useResource(async () => {
    if (!plantId) return [];
    const rows = await readingsApi.forPlant(plantId, { start: readingsSince(7), limit: 500 });
    const sorted = latestReadings(rows, limit)
      .map((r) => ({ at: parseApiDate(r.timestamp), generated: Number(r.kwh_generated), delivered: Number(r.kwh_delivered) }))
      .sort((a, b) => a.at - b.at);                                 // oldest to newest for the chart
    const out = [];
    sorted.forEach((r, i) => {
      if (i > 0 && r.at - sorted[i - 1].at > GAP_MS) out.push({ t: '', generated: null, delivered: null });
      out.push({
        t: r.at.toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', hour12: false }),
        generated: r.generated,
        delivered: r.delivered,
      });
    });
    return out;
  }, [plantId]);
}
