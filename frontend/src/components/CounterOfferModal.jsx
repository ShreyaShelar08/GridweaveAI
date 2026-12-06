import { useState } from 'react';
import Field from './ui/Field';
import Modal from './ui/Modal';
import { readForm } from '../utils/format';

// Counter-offer (CounterOffer schema): new price, optionally new monthly kWh, and a note.
export default function CounterOfferModal({ contract, onSubmit, onClose }) {
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    const f = readForm(e);
    setBusy(true);
    await onSubmit(contract.id, {
      price_per_kwh: Number(f.price_per_kwh),
      monthly_kwh: Number(f.monthly_kwh),
      note: f.note || '',
    });
    setBusy(false);
  };
  return (
    <Modal title={`Counter-offer on contract #${contract.id}`} subtitle="The other party can then accept, counter again, or reject." onClose={onClose}>
      <form onSubmit={submit}>
        <div className="form-grid">
          <Field label="Price (₹ per kWh)" name="price_per_kwh" type="number" min="0.01" step="0.01" defaultValue={contract.price_per_kwh} />
          <Field label="Energy (kWh per month)" name="monthly_kwh" type="number" min="1" step="any" defaultValue={contract.monthly_kwh} />
          <Field label="Note (optional)" name="note" required={false} />
        </div>
        <button type="submit" className="btn primary" disabled={busy}>{busy ? 'Sending…' : 'Send counter-offer'}</button>
      </form>
    </Modal>
  );
}
