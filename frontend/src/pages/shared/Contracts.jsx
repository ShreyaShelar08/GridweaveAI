import { useState } from 'react';
import { Download } from 'lucide-react';
import ContractDetailModal from '../../components/ContractDetailModal';
import CounterOfferModal from '../../components/CounterOfferModal';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import StatusPill from '../../components/ui/StatusPill';
import { useRole } from '../../context/RoleContext';
import { useToast } from '../../context/ToastContext';
import { useLookups } from '../../hooks/useLookups';
import { useResource } from '../../hooks/useResource';
import { contractsApi } from '../../services/endpoints';
import { downloadCsv, formatDate, inr, kwh } from '../../utils/format';

const OPEN = ['proposed', 'negotiating'];

// "My Contracts" (seller + buyer) and "Contract Monitoring" (admin).
// Rules from the backend: only the party who did NOT make the last offer can accept or counter.
export default function Contracts() {
  const role = useRole();
  const { notify } = useToast();
  const contracts = useResource(() => contractsApi.list());
  const { plantName, buyerName } = useLookups();
  const [detailId, setDetailId] = useState(null);
  const [counter, setCounter] = useState(null);

  const run = async (fn, message) => {
    try {
      await fn();
      notify(message);
      contracts.reload();
      return true;
    } catch (e) {
      notify(e.message);
      return false;
    }
  };

  const sendCounter = async (id, body) => {
    if (await run(() => contractsApi.negotiate(id, body), 'Counter-offer sent')) setCounter(null);
  };

  const exportCsv = () =>
    downloadCsv('contracts.csv', [
      ['Contract', 'Plant', 'Buyer', 'kWh/month', 'Price per kWh', 'Monthly value', 'Start', 'End', 'Status'],
      ...(contracts.data || []).map((c) => [c.id, plantName(c.plant_id), buyerName(c.buyer_id), c.monthly_kwh, c.price_per_kwh, c.price_per_kwh * c.monthly_kwh, c.start_date, c.end_date, c.status]),
    ]);

  return (
    <>
      <PageHeader
        title={role === 'admin' ? 'Contract Monitoring' : 'My Contracts'}
        subtitle="Propose, negotiate and activate energy agreements."
        actions={<button type="button" className="btn ghost" onClick={exportCsv} disabled={!contracts.data}><Download size={16} /> Export</button>}
      />
      <section className="panel">
        <Async res={contracts}>
          {(data) => data.length === 0 ? (
            <p className="muted">No contracts yet.{role === 'buyer' && ' Propose one from the Marketplace.'}</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Contract</th><th>Plant</th>{role !== 'buyer' && <th>Buyer</th>}<th>Energy</th><th>Monthly value</th><th>Period</th><th>Status</th><th>Action</th></tr>
                </thead>
                <tbody>
                  {data.map((c) => {
                    const open = OPEN.includes(c.status);
                    const myTurn = open && c.last_offer_by !== role && role !== 'admin';
                    return (
                      <tr key={c.id}>
                        <td><b>#{c.id}</b></td>
                        <td>{plantName(c.plant_id)}</td>
                        {role !== 'buyer' && <td>{buyerName(c.buyer_id)}</td>}
                        <td>{kwh(c.monthly_kwh)}/mo<br /><small className="muted">₹{Number(c.price_per_kwh).toFixed(2)}/kWh</small></td>
                        <td>{inr(c.price_per_kwh * c.monthly_kwh)}</td>
                        <td>{formatDate(c.start_date)} – {formatDate(c.end_date)}</td>
                        <td><StatusPill value={c.status} /></td>
                        <td>
                          <div className="row-actions">
                            <button type="button" className="text-btn" onClick={() => setDetailId(c.id)}>Details</button>
                            {myTurn && <button type="button" className="btn primary small" onClick={() => run(() => contractsApi.accept(c.id), `Contract #${c.id} is now active`)}>Accept</button>}
                            {myTurn && <button type="button" className="btn ghost small" onClick={() => setCounter(c)}>Counter</button>}
                            {open && role !== 'admin' && <button type="button" className="btn ghost small" onClick={() => run(() => contractsApi.reject(c.id), `Contract #${c.id} rejected`)}>Reject</button>}
                            {open && role !== 'admin' && !myTurn && <small className="muted">Waiting for the other party</small>}
                            {c.status === 'active' && role !== 'admin' && <button type="button" className="btn ghost small" onClick={() => run(() => contractsApi.terminate(c.id), `Contract #${c.id} terminated`)}>Terminate</button>}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Async>
      </section>
      {detailId && <ContractDetailModal id={detailId} plantName={plantName} buyerName={buyerName} onClose={() => setDetailId(null)} />}
      {counter && <CounterOfferModal contract={counter} onSubmit={sendCounter} onClose={() => setCounter(null)} />}
    </>
  );
}
