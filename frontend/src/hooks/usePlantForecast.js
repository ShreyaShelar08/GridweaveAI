import { mlApi } from '../services/endpoints';
import { normalizeForecast } from '../utils/forecast';
import { useResource } from './useResource';

// Next `hours` hours of expected generation for one plant, shaped for the chart.
export function usePlantForecast(plantId, hours = 48) {
  return useResource(async () => {
    if (!plantId) return [];
    return normalizeForecast(await mlApi.forecast(plantId, hours));
  }, [plantId, hours]);
}
