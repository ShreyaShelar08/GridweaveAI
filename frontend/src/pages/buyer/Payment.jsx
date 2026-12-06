import { useState } from 'react';
import { FileDown } from 'lucide-react';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import StatusPill from '../../components/ui/StatusPill';
import { useToast } from '../../context/ToastContext';
import { combine, useResource } from '../../hooks/useResource';
import { billingApi } from '../../services/endpoints';
import { formatDateTime, inr } from '../../utils/format';

// Two-step payment from the backend README:
//  1) POST /billing/invoices/{id}/pay  -> creates a gateway order
//  2) POST /billing/payments/confirm   -> (test mode only) pretend the gateway said success/failure
export default function Payment() {
  const { notify } = useToast();
  const invoices = useResource(() => billingApi.invoices());
  const payments = useResource(() => billingApi.payments());
  const [chosen, setChosen] = useState('');
  const [busy, setBusy] = useState(false);

  const pay = async (invoice, outcome) => {
    setBusy(true);
    try {
      const order = await billingApi.pay(invoice.id);
      const simulated = order.mode === 'test' || !order.key_id;
      if (!simulated) {
        notify(`Live Razorpay order ${order.gateway_order_id} created. Razorpay Checkout is not wired in this frontend yet.`);
      } else {
        await billingApi.confirm(order.gateway_order_id, outcome);
        notify(outcome === 'success' ? 'Test payment successful' : 'Test payment failed (simulated)');
      }
      setChosen('');
      invoices.reload();
      payments.reload();
    } catch (e) {
      notify(e.message);
    }
    setBusy(false);
  };

  const receipt = async (p) => {
    try { await billingApi.downloadReceipt(p.id, p.receipt_number || `receipt-${p.id}`); } catch (e) { notify(e.message); }
  };

  return (
    <>
      <PageHeader title="Payment" subtitle="Test payment page. No real money is charged." />
      <Async res={combine(invoices, payments)}>
        {() => {
          const unpaid = invoices.data.filter((i) => i.status === 'issued');
          const invoice = unpaid.find((i) => String(i.id) === String(chosen)) || unpaid[0];
          return (
            <>
              <section className="panel form-panel">
                <h3>Pay an invoice</h3>
                <p>The payment gateway is simulated while the backend runs with PAYMENT_MODE=test. Do not enter real card details.</p>
                {!invoice ? <p className="muted">All invoices are paid. Nothing to pay right now.</p> : (
                  <>
                    <label className="field" style={{ maxWidth: 380, marginTop: 18 }}>
                      <span>Invoice</span>
                      <select value={invoice.id} onChange={(e) => setChosen(e.target.value)}>
                        {unpaid.map((i) => <option key={i.id} value={i.id}>{i.invoice_number || `INV-${i.id}`} · {inr(i.total)}</option>)}
                      </select>
                    </label>
                    <div className="payment-box">
                      <b>{invoice.invoice_number || `Invoice ${invoice.id}`}</b>
                      <strong>{inr(invoice.total)}</strong>
                      <small>{Number(invoice.kwh_billed).toLocaleString('en-IN')} kWh · tax {inr(invoice.tax_amount)} · test mode</small>
                    </div>
                    <div className="row-actions">
                      <button type="button" className="btn primary" disabled={busy} onClick={() => pay(invoice, 'success')}>Pay {inr(invoice.total)} (test)</button>
                      <button type="button" className="btn ghost" disabled={busy} onClick={() => pay(invoice, 'failure')}>Simulate failed payment</button>
                    </div>
                  </>
                )}
              </section>
              <section className="panel">
                <div className="panel-head"><div><h3>Payment history</h3><p>Every attempt is recorded</p></div></div>
                {payments.data.length === 0 ? <p className="muted">No payments yet.</p> : (
                  <div className="table-wrap">
                    <table>
                      <thead><tr><th>When</th><th>Invoice</th><th>Amount</th><th>Status</th><th>Receipt</th></tr></thead>
                      <tbody>
                        {payments.data.map((p) => (
                          <tr key={p.id}>
                            <td>{formatDateTime(p.created_at)}</td><td>{p.invoice_number || `#${p.invoice_id}`}</td><td>{inr(p.amount)}</td>
                            <td><StatusPill value={p.status} />{p.failure_reason && <small className="muted"> {p.failure_reason}</small>}</td>
                            <td>{p.status === 'succeeded' ? <button type="button" className="text-btn" onClick={() => receipt(p)}><FileDown size={14} /> PDF</button> : '—'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </>
          );
        }}
      </Async>
    </>
  );
}
