import { useState } from 'react';
import Field from './ui/Field';
import Modal from './ui/Modal';
import { addMonths, inr, isoDate, readForm } from '../utils/format';

// Buyer proposes a contract for a plant (ContractCreate schema).
export default function ProposeModal({ plant, monthlyDemand, onSubmit, onClose }) {
  const today = new Date();
  const [price, setPrice] = useState(plant.ask_price_per_kwh);
  const [kwh, setKwh] = useState(Math.max(100, Math.round(monthlyDemand || 10000)));
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    const f = readForm(e);
    setBusy(true);
    const ok = await onSubmit({
      plant_id: plant.id,
      price_per_kwh: Number(f.price_per_kwh),
      monthly_kwh: Number(f.monthly_kwh),
      start_date: f.start_date,
      end_date: f.end_date,
      note: f.note || '',
    });
    setBusy(false);
    return ok;
  };

  return (
    <Modal title={`Propose contract: ${plant.name}`} subtitle={`Seller asks ₹${Number(plant.ask_price_per_kwh).toFixed(2)}/kWh. You can offer a different price.`} onClose={onClose}>
      <form onSubmit={submit}>
        <div className="form-grid">
          <Field label="Your price (₹ per kWh)" name="price_per_kwh" type="number" min="0.01" step="0.01" value={price} onChange={(e) => setPrice(e.target.value)} />
          <Field label="Energy (kWh per month)" name="monthly_kwh" type="number" min="1" step="any" value={kwh} onChange={(e) => setKwh(e.target.value)} />
          <Field label="Start date" name="start_date" type="date" defaultValue={isoDate(addMonths(today, 0))} />
          <Field label="End date" name="end_date" type="date" defaultValue={isoDate(addMonths(today, 12))} />
          <Field label="Note to seller (optional)" name="note" required={false} placeholder="e.g. Need daytime supply" />
          <div className="field"><span>Estimated monthly value</span><div className="readonly">{inr(Number(price) * Number(kwh))}</div></div>
        </div>
        <button type="submit" className="btn primary" disabled={busy}>{busy ? 'Sending…' : 'Send proposal'}</button>
      </form>
    </Modal>
  );
}
