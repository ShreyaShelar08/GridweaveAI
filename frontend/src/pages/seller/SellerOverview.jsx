import { Activity, FileText, Plus, Sun, Wallet } from 'lucide-react';
import { Link } from 'react-router-dom';
import ForecastChart from '../../components/charts/ForecastChart';
import GenerationChart from '../../components/charts/GenerationChart';
import PlantTable from '../../components/PlantTable';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import { StatCard, StatGrid } from '../../components/ui/StatCard';
import { combine, useResource } from '../../hooks/useResource';
import { usePlantForecast } from '../../hooks/usePlantForecast';
import { usePlantReadings } from '../../hooks/usePlantReadings';
import { billingApi, contractsApi, plantsApi } from '../../services/endpoints';
import { capacityLabel, inr } from '../../utils/format';

export default function SellerOverview() {
  const plants = useResource(() => plantsApi.mine());
  const contracts = useResource(() => contractsApi.list());
  const invoices = useResource(() => billingApi.invoices());
  const readings = usePlantReadings(plants.data?.[0]?.id);
  const forecast = usePlantForecast(plants.data?.[0]?.id, 48);

  return (
    <>
      <PageHeader
        title="Seller Dashboard"
        subtitle="Here’s what’s happening with your renewable energy activity."
        actions={<Link className="btn primary" to="/seller/register-plant"><Plus size={17} /> Register plant</Link>}
      />
      <Async res={combine(plants, contracts, invoices)}>
        {() => {
          const active = contracts.data.filter((c) => c.status === 'active').length;
          const needsReply = contracts.data.filter((c) => ['proposed', 'negotiating'].includes(c.status) && c.last_offer_by !== 'seller').length;
          const outstanding = invoices.data.filter((i) => i.status === 'issued').reduce((s, i) => s + Number(i.total), 0);
          const capacity = plants.data.reduce((s, p) => s + Number(p.capacity_kw), 0);
          return (
            <>
              <StatGrid>
                <StatCard icon={Sun} label="My plants" value={plants.data.length} note={`${plants.data.filter((p) => p.status === 'listed').length} listed in marketplace`} />
                <StatCard icon={Activity} label="Total capacity" value={capacityLabel(capacity)} note="Across all plants" />
                <StatCard icon={FileText} label="Active contracts" value={active} note={`${needsReply} waiting for your reply`} />
                <StatCard icon={Wallet} label="Awaiting payment" value={inr(outstanding)} note="Issued, unpaid invoices" />
              </StatGrid>
              <GenerationChart
                title="Recent generation"
                subtitle={plants.data[0] ? `${plants.data[0].name} · last readings` : 'Register a plant to see readings'}
                data={readings.data || []}
              />
              <ForecastChart
                title="Forecast: next 48 hours"
                subtitle={plants.data[0] ? `${plants.data[0].name} · from the live weather forecast and the PV model` : ''}
                res={forecast}
              />
              <section className="panel">
                <div className="panel-head">
                  <div><h3>My plants</h3><p>Your registered solar assets</p></div>
                  <Link className="text-btn" to="/seller/plants">View all →</Link>
                </div>
                <PlantTable data={plants.data.slice(0, 3)} />
              </section>
            </>
          );
        }}
      </Async>
    </>
  );
}
