import PlantTable from '../../components/PlantTable';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import { useResource } from '../../hooks/useResource';
import { plantsApi } from '../../services/endpoints';

// The backend has no plant-approval step, so this is a read-only view of the marketplace.
export default function AdminPlants() {
  const plants = useResource(() => plantsApi.marketplace());
  return (
    <>
      <PageHeader title="Listed Plants" subtitle="All plants currently listed in the marketplace (read-only)." />
      <section className="panel"><Async res={plants}>{(data) => <PlantTable data={data} />}</Async></section>
    </>
  );
}
