import { useRole } from '../context/RoleContext';
import { buyersApi, plantsApi } from '../services/endpoints';
import { useResource } from './useResource';

// Contracts and invoices only contain ids (plant_id, buyer_id). This turns them into names.
// Lists that the current role isn't allowed to read just fall back to "Plant #3".
export function useLookups() {
  const role = useRole();
  const plants = useResource(
    () => (role === 'seller' ? plantsApi.mine() : plantsApi.marketplace()).catch(() => []),
    [role],
  );
  const buyers = useResource(
    () => (role === 'buyer' ? buyersApi.me().then((b) => [b]) : buyersApi.list()).catch(() => []),
    [role],
  );
  return {
    plantName: (id) => plants.data?.find((p) => p.id === id)?.name ?? `Plant #${id}`,
    buyerName: (id) => buyers.data?.find((b) => b.id === id)?.org_name ?? `Buyer #${id}`,
  };
}
