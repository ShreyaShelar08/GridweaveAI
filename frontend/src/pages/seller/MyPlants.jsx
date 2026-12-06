import { Download, Plus } from 'lucide-react';
import { Link } from 'react-router-dom';
import PlantTable from '../../components/PlantTable';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import { useResource } from '../../hooks/useResource';
import { plantsApi } from '../../services/endpoints';
import { capacityLabel, downloadCsv } from '../../utils/format';

export default function MyPlants() {
  const plants = useResource(() => plantsApi.mine());

  const exportCsv = () =>
    downloadCsv('my-plants.csv', [
      ['Plant', 'City', 'State', 'Capacity', 'Ask price (INR/kWh)', 'Status'],
      ...(plants.data || []).map((p) => [p.name, p.city, p.state, capacityLabel(p.capacity_kw), p.ask_price_per_kwh, p.status]),
    ]);

  return (
    <>
      <PageHeader
        title="My Plants"
        subtitle="Registered solar installations."
        actions={
          <>
            <button type="button" className="btn ghost" onClick={exportCsv} disabled={!plants.data}><Download size={16} /> Export</button>
            <Link className="btn primary" to="/seller/register-plant"><Plus size={17} /> Register plant</Link>
          </>
        }
      />
      <section className="panel"><Async res={plants}>{(data) => <PlantTable data={data} />}</Async></section>
    </>
  );
}
