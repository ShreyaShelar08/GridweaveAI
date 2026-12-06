// Ranking for the "AI Recommendations" page.
// 1) parseMlMatches() reads the answer of GET /ml/matches (Shreya's model) if it is usable.
// 2) scorePlants() is a simple, explainable fallback computed in the browser.

export function parseMlMatches(raw) {
  const list = Array.isArray(raw) ? raw : raw?.matches || raw?.results || null;
  if (!Array.isArray(list)) return null;
  const map = new Map();
  list.forEach((m, rank) => {
    const id = m?.plant_id ?? m?.plant?.id ?? m?.id;
    if (id == null) return;
    let score = m.score ?? m.match_score ?? m.match ?? m.similarity ?? null;
    if (score != null) {
      score = Number(score);
      if (score <= 1) score *= 100;
      score = Math.min(99, Math.round(score));
    }
    const reasons = Array.isArray(m.reasons) ? m.reasons : m.reason ? [m.reason] : [];
    map.set(id, { score, reasons, rank });
  });
  return map.size ? map : null;
}

export function scorePlants(plants, buyer) {
  if (!plants.length) return [];
  const prices = plants.map((p) => Number(p.ask_price_per_kwh));
  const min = Math.min(...prices);
  const max = Math.max(...prices);
  const monthlyDemand = buyer ? Number(buyer.annual_demand_kwh) / 12 : 0;
  const maxPrice = buyer ? Number(buyer.max_price_per_kwh) : Infinity;

  return plants
    .map((p) => {
      const price = Number(p.ask_price_per_kwh);
      const priceScore = max === min ? 1 : (max - price) / (max - min);
      const sameCity = buyer && p.city.trim().toLowerCase() === (buyer.city || '').trim().toLowerCase();
      const monthlyCapacity = Number(p.capacity_kw) * 120; // rough kWh a plant produces per month
      const fit = monthlyDemand ? Math.min(monthlyCapacity, monthlyDemand) / Math.max(monthlyCapacity, monthlyDemand) : 0.5;
      const withinBudget = price <= maxPrice;
      const raw = 0.4 * priceScore + 0.3 * (sameCity ? 1 : 0.4) + 0.3 * fit;
      const match = Math.round(55 + 44 * raw * (withinBudget ? 1 : 0.6));

      const reasons = [];
      if (priceScore === 1 && max !== min) reasons.push('Lowest price');
      if (sameCity) reasons.push('Same city as your facility');
      if (fit >= 0.7) reasons.push('Capacity fits your demand');
      if (withinBudget) reasons.push('Within your max price');
      else reasons.push('Above your max price');
      return { ...p, match, reasons };
    })
    .sort((a, b) => b.match - a.match);
}
