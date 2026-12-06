import Modal from './ui/Modal';
import Async from './ui/Async';
import StatusPill from './ui/StatusPill';
import { useResource } from '../hooks/useResource';
import { contractsApi } from '../services/endpoints';
import { formatDate, formatDateTime, inr, kwh } from '../utils/format';

// Shows one contract with its full negotiation history (GET /contracts/{id}).
export default function ContractDetailModal({ id, plantName, buyerName, onClose }) {
  const res = useResource(() => contractsApi.get(id), [id]);
  return (
    <Modal title={`Contract #${id}`} subtitle="Agreement details and negotiation history" onClose={onClose}>
      <Async res={res}>
        {(c) => (
          <>
            <dl className="detail-list">
              <div><dt>Plant</dt><dd>{plantName(c.plant_id)}</dd></div>
              <div><dt>Buyer</dt><dd>{buyerName(c.buyer_id)}</dd></div>
              <div><dt>Energy</dt><dd>{kwh(c.monthly_kwh)} / month</dd></div>
              <div><dt>Price</dt><dd>₹{Number(c.price_per_kwh).toFixed(2)} / kWh</dd></div>
              <div><dt>Monthly value</dt><dd>{inr(c.price_per_kwh * c.monthly_kwh)}</dd></div>
              <div><dt>Period</dt><dd>{formatDate(c.start_date)} – {formatDate(c.end_date)}</dd></div>
              <div><dt>Status</dt><dd><StatusPill value={c.status} /></dd></div>
            </dl>
            <h4 style={{ margin: '18px 0 8px' }}>Offer history</h4>
            <div className="table-wrap">
              <table>
                <thead><tr><th>When</th><th>By</th><th>Price</th><th>kWh/mo</th><th>Note</th></tr></thead>
                <tbody>
                  {(c.offers || []).map((o) => (
                    <tr key={o.id}>
                      <td>{formatDateTime(o.created_at)}</td><td>{o.offered_by_role}</td>
                      <td>₹{Number(o.price_per_kwh).toFixed(2)}</td><td>{Number(o.monthly_kwh).toLocaleString('en-IN')}</td><td>{o.note || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </Async>
    </Modal>
  );
}
