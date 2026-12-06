import { useState } from 'react';
import GenerationChart from '../../components/charts/GenerationChart';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import { useToast } from '../../context/ToastContext';
import { usePlantReadings } from '../../hooks/usePlantReadings';
import { useResource } from '../../hooks/useResource';
import { plantsApi, readingsApi } from '../../services/endpoints';

// Fake but realistic hourly meter data: a sun curve scaled by plant capacity.
function simulate(plant, hours) {
  const now = new Date();
  now.setMinutes(0, 0, 0);
  const items = [];
  for (let i = hours; i >= 1; i--) {
    const ts = new Date(now.getTime() - i * 3600 * 1000);
    const sun = Math.max(0, Math.sin((Math.PI * (ts.getHours() - 6)) / 12));
    const generated = +(Number(plant.capacity_kw) * sun * 0.75 * (0.9 + Math.random() * 0.2)).toFixed(2);
    items.push({ plant_id: plant.id, timestamp: ts.toISOString(), kwh_generated: generated, kwh_delivered: +(generated * 0.97).toFixed(2), source: 'simulator' });
  }
  return items;
}

export default function PushReadings() {
  const { notify } = useToast();
  const plants = useResource(() => plantsApi.mine());
  const [plantId, setPlantId] = useState('');
  const [hours, setHours] = useState(24);
  const [busy, setBusy] = useState(false);

  const selected = plants.data?.find((p) => String(p.id) === String(plantId)) || plants.data?.[0];
  const readings = usePlantReadings(selected?.id, 72);

  const send = async () => {
    setBusy(true);
    try {
      const r = await readingsApi.bulk(simulate(selected, Number(hours)));
      notify(`${r.inserted} readings saved, ${r.skipped_duplicates} duplicates skipped`);
      readings.reload();
    } catch (e) {
      notify(e.message);
    }
    setBusy(false);
  };

  return (
    <>
      <PageHeader title="Push Readings" subtitle="Send simulated meter readings so billing has energy to invoice." />
      <section className="panel form-panel">
        <h3>Meter simulator</h3>
        <p>Readings are stored per hour and linked to your active contract automatically. Sending the same hours twice only skips duplicates.</p>
        <Async res={plants}>
          {(data) => data.length === 0 ? <p className="muted">Register a plant first.</p> : (
            <div className="form-grid">
              <label className="field"><span>Plant</span>
                <select value={selected?.id ?? ''} onChange={(e) => setPlantId(e.target.value)}>
                  {data.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </label>
              <label className="field"><span>Hours of data</span>
                <select value={hours} onChange={(e) => setHours(e.target.value)}>
                  {[24, 72, 168, 720].map((h) => <option key={h} value={h}>Last {h} hours{h === 720 ? ' (30 days)' : ''}</option>)}
                </select>
              </label>
            </div>
          )}
        </Async>
        {selected && <button type="button" className="btn primary" disabled={busy} onClick={send}>{busy ? 'Sending…' : 'Generate & send readings'}</button>}
      </section>
      {selected && <GenerationChart title="Latest readings" subtitle={selected.name} data={readings.data || []} />}
    </>
  );
}
