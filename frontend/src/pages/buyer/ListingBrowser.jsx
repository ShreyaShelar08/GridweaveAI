import { useState } from 'react';
import { Search } from 'lucide-react';
import ListingCard from '../../components/ListingCard';
import ProposeModal from '../../components/ProposeModal';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { combine, useResource } from '../../hooks/useResource';
import { contractsApi, mlApi, plantsApi } from '../../services/endpoints';
import { parseMlMatches, scorePlants } from '../../utils/recommend';

// Marketplace (all listed plants) and AI Recommendations (same plants, ranked) share this page.
export default function ListingBrowser({ recommended = false }) {
  const { user } = useAuth();
  const { notify } = useToast();
  const buyer = user.buyer_profile;
  const plants = useResource(() => plantsApi.marketplace());
  const contracts = useResource(() => contractsApi.list());
  const ml = useResource(() => (recommended ? mlApi.matches().catch(() => null) : Promise.resolve(null)), [recommended]);
  const [query, setQuery] = useState('');
  const [selected, setSelected] = useState(null);

  const build = () => {
    const all = plants.data;
    if (!recommended) return { list: all, source: '' };
    const parsed = parseMlMatches(ml.data);
    if (parsed) {
      const list = all
        .filter((p) => parsed.has(p.id))
        .map((p) => ({ ...p, match: parsed.get(p.id).score, reasons: parsed.get(p.id).reasons, rank: parsed.get(p.id).rank }))
        .sort((a, b) => a.rank - b.rank);
      return { list, source: 'Ranked by the GridWeave ML matching service.' };
    }
    return { list: scorePlants(all, buyer), source: 'Estimated in the browser from price, city and capacity (the ML endpoint returned no usable matches yet).' };
  };

  const hasOpen = (p) => (contracts.data || []).some((c) => c.plant_id === p.id && ['proposed', 'negotiating', 'active'].includes(c.status));

  const propose = async (payload) => {
    try {
      await contractsApi.create(payload);
      notify('Contract proposal sent to the seller');
      setSelected(null);
      contracts.reload();
      return true;
    } catch (e) {
      notify(e.message);
      return false;
    }
  };

  return (
    <>
      <PageHeader
        title={recommended ? 'AI Recommendations' : 'Marketplace'}
        subtitle={recommended ? 'Plants that fit your organisation best.' : 'Compare renewable energy offers from solar producers.'}
      />
      <section className="panel">
        <Async res={combine(plants, contracts, ml)}>
          {() => {
            const { list, source } = build();
            const shown = list.filter((p) => `${p.name} ${p.city} ${p.state}`.toLowerCase().includes(query.toLowerCase()));
            return (
              <>
                <div className="panel-head">
                  <div>
                    <h3>{recommended ? 'Best matches for your profile' : 'Available plants'}</h3>
                    <p>{recommended ? source : 'Search by plant name or city.'}</p>
                  </div>
                </div>
                <div className="toolbar">
                  <div className="search"><Search size={16} />
                    <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search plant or city..." aria-label="Search" /></div>
                </div>
                {shown.length === 0 ? <p className="muted">{plants.data.length ? `No plants match “${query}”.` : 'No plants are listed yet.'}</p> : (
                  <div className="listing-grid">
                    {shown.map((p) => <ListingCard key={p.id} plant={p} proposed={hasOpen(p)} onPropose={setSelected} />)}
                  </div>
                )}
              </>
            );
          }}
        </Async>
      </section>
      {selected && <ProposeModal plant={selected} monthlyDemand={buyer ? Number(buyer.annual_demand_kwh) / 12 : 0} onSubmit={propose} onClose={() => setSelected(null)} />}
    </>
  );
}
