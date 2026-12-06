import { Activity, FileText, Leaf, Wallet } from 'lucide-react';
import { Link } from 'react-router-dom';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import { StatCard, StatGrid } from '../../components/ui/StatCard';
import { useAuth } from '../../context/AuthContext';
import { combine, useResource } from '../../hooks/useResource';
import { billingApi, contractsApi, plantsApi } from '../../services/endpoints';
import { inr, kwh } from '../../utils/format';

export default function BuyerOverview() {
  const { user } = useAuth();
  const buyer = user.buyer_profile;
  const contracts = useResource(() => contractsApi.list());
  const invoices = useResource(() => billingApi.invoices());
  const plants = useResource(() => plantsApi.marketplace());

  const monthly = buyer ? Number(buyer.annual_demand_kwh) / 12 : 0;

  return (
    <>
      <PageHeader title="Buyer Dashboard" subtitle="Here’s what’s happening with your renewable energy activity." />
      <Async res={combine(contracts, invoices, plants)}>
        {() => {
          const active = contracts.data.filter((c) => c.status === 'active');
          const contracted = active.reduce((s, c) => s + Number(c.monthly_kwh), 0);
          const pct = monthly ? Math.min(100, Math.round((contracted / monthly) * 100)) : 0;
          const due = invoices.data.filter((i) => i.status === 'issued');
          return (
            <>
              <StatGrid>
                <StatCard icon={Activity} label="Monthly demand" value={kwh(monthly)} note={buyer?.org_name} />
                <StatCard icon={Leaf} label="Solar contracted" value={`${pct}%`} note={`${kwh(contracted)} per month`} />
                <StatCard icon={FileText} label="Active contracts" value={active.length} note={`${contracts.data.filter((c) => ['proposed', 'negotiating'].includes(c.status)).length} in negotiation`} />
                <StatCard icon={Wallet} label="Amount due" value={inr(due.reduce((s, i) => s + Number(i.total), 0))} note={`${due.length} unpaid invoice${due.length === 1 ? '' : 's'}`} />
              </StatGrid>
              <section className="panel">
                <div className="panel-head">
                  <div><h3>Marketplace highlights</h3><p>Plants currently listed</p></div>
                  <Link className="text-btn" to="/buyer/marketplace">View all →</Link>
                </div>
                <div className="activity-list">
                  {plants.data.slice(0, 3).map((p) => (
                    <div className="activity-item" key={p.id}>
                      <div className="activity-icon"><Activity size={16} /></div>
                      <div><b>{p.name}: ₹{Number(p.ask_price_per_kwh).toFixed(2)}/kWh</b><small>{p.city}, {p.state} · {Number(p.capacity_kw).toLocaleString('en-IN')} kW</small></div>
                    </div>
                  ))}
                  {plants.data.length === 0 && <p className="muted">No plants are listed yet.</p>}
                </div>
              </section>
            </>
          );
        }}
      </Async>
    </>
  );
}
