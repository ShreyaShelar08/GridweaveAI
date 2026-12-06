import { useState } from 'react';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import StatusPill from '../../components/ui/StatusPill';
import { useToast } from '../../context/ToastContext';
import { useResource } from '../../hooks/useResource';
import { plantsApi } from '../../services/endpoints';
import { capacityLabel } from '../../utils/format';

function Row({ plant, onSaved }) {
  const { notify } = useToast();
  const [price, setPrice] = useState(plant.ask_price_per_kwh);
  const [status, setStatus] = useState(plant.status);
  const [busy, setBusy] = useState(false);
  const dirty = Number(price) !== Number(plant.ask_price_per_kwh) || status !== plant.status;

  const save = async () => {
    setBusy(true);
    try {
      await plantsApi.update(plant.id, { ask_price_per_kwh: Number(price), status });
      notify(`${plant.name} updated`);
      onSaved();
    } catch (e) {
      notify(e.message);
    }
    setBusy(false);
  };

  return (
    <tr>
      <td><b>{plant.name}</b></td>
      <td>{capacityLabel(plant.capacity_kw)}</td>
      <td>
        <input className="inline-input" type="number" min="0.01" step="0.01" value={price} onChange={(e) => setPrice(e.target.value)} aria-label={`Price for ${plant.name}`} />
      </td>
      <td>
        <select className="inline-input" value={status} onChange={(e) => setStatus(e.target.value)} aria-label={`Status for ${plant.name}`}>
          <option value="listed">Listed (visible to buyers)</option>
          <option value="unlisted">Unlisted (hidden)</option>
        </select>
      </td>
      <td><StatusPill value={plant.status} /></td>
      <td><button type="button" className="btn primary small" disabled={!dirty || busy} onClick={save}>Save</button></td>
    </tr>
  );
}

// In this backend a plant IS the listing: its asking price + "listed" status.
export default function ListingsPricing() {
  const plants = useResource(() => plantsApi.mine());
  return (
    <>
      <PageHeader title="Listings & Pricing" subtitle="Control what buyers see in the Marketplace." />
      <section className="panel">
        <Async res={plants}>
          {(data) => data.length === 0 ? <p className="muted">Register a plant first.</p> : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Plant</th><th>Capacity</th><th>Ask price (₹/kWh)</th><th>Visibility</th><th>Current</th><th /></tr></thead>
                <tbody>{data.map((p) => <Row key={`${p.id}-${p.ask_price_per_kwh}-${p.status}`} plant={p} onSaved={plants.reload} />)}</tbody>
              </table>
            </div>
          )}
        </Async>
      </section>
    </>
  );
}
