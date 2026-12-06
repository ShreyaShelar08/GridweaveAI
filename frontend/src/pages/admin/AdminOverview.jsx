import { FileText, Users, Wallet, Zap } from 'lucide-react';
import Async from '../../components/ui/Async';
import KeyValueStats from '../../components/ui/KeyValueStats';
import PageHeader from '../../components/ui/PageHeader';
import { StatCard, StatGrid } from '../../components/ui/StatCard';
import { combine, useResource } from '../../hooks/useResource';
import { adminApi, billingApi, contractsApi } from '../../services/endpoints';
import { inr, kwh } from '../../utils/format';

export default function AdminOverview() {
  const users = useResource(() => adminApi.users());
  const contracts = useResource(() => contractsApi.list());
  const invoices = useResource(() => billingApi.invoices());
  const stats = useResource(() => adminApi.stats().catch(() => null));

  return (
    <>
      <PageHeader title="Admin Overview" subtitle="Platform health and activity across GridWeave." />
      <Async res={combine(users, contracts, invoices, stats)}>
        {() => {
          const active = contracts.data.filter((c) => c.status === 'active');
          const billed = invoices.data.reduce((s, i) => s + Number(i.total), 0);
          const collected = invoices.data.filter((i) => i.status === 'paid').reduce((s, i) => s + Number(i.total), 0);
          const byRole = (r) => users.data.filter((u) => u.role === r).length;
          return (
            <>
              <StatGrid>
                <StatCard icon={Users} label="Users" value={users.data.length} note={`${byRole('seller')} sellers · ${byRole('buyer')} buyers`} />
                <StatCard icon={FileText} label="Active contracts" value={active.length} note={`${contracts.data.length} in total`} />
                <StatCard icon={Zap} label="Energy contracted" value={kwh(active.reduce((s, c) => s + Number(c.monthly_kwh), 0))} note="Per month" />
                <StatCard icon={Wallet} label="Collected" value={inr(collected)} note={`of ${inr(billed)} billed`} />
              </StatGrid>
              <section className="panel">
                <div className="panel-head"><div><h3>Platform statistics</h3><p>From the backend /admin/stats endpoint</p></div></div>
                {stats.data ? <KeyValueStats data={stats.data} /> : <p className="muted">The stats endpoint returned nothing.</p>}
              </section>
            </>
          );
        }}
      </Async>
    </>
  );
}
