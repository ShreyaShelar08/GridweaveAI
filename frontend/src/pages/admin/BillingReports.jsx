import { Download } from 'lucide-react';
import Async from '../../components/ui/Async';
import KeyValueStats from '../../components/ui/KeyValueStats';
import PageHeader from '../../components/ui/PageHeader';
import StatusPill from '../../components/ui/StatusPill';
import { useToast } from '../../context/ToastContext';
import { combine, useResource } from '../../hooks/useResource';
import { billingApi, reportsApi } from '../../services/endpoints';
import { formatDate, formatDateTime, inr } from '../../utils/format';
import { invoiceStatus } from '../shared/Invoices';

export default function BillingReports() {
  const { notify } = useToast();
  const summary = useResource(() => reportsApi.summary().catch(() => null));
  const invoices = useResource(() => billingApi.invoices());
  const payments = useResource(() => billingApi.payments());

  const get = (fn) => async () => { try { await fn(); } catch (e) { notify(e.message); } };

  return (
    <>
      <PageHeader
        title="Billing & Reports"
        subtitle="Invoices, payments and downloadable reports."
        actions={
          <>
            <button type="button" className="btn ghost" onClick={get(reportsApi.downloadInvoicesCsv)}><Download size={16} /> Invoices CSV</button>
            <button type="button" className="btn ghost" onClick={get(reportsApi.downloadTransactionsCsv)}><Download size={16} /> Transactions CSV</button>
            <button type="button" className="btn ghost" onClick={get(reportsApi.downloadInvoicesPdf)}><Download size={16} /> Invoices PDF</button>
          </>
        }
      />
      <Async res={combine(summary, invoices, payments)}>
        {() => (
          <>
            <section className="panel">
              <div className="panel-head"><div><h3>Summary</h3><p>Totals from /reports/summary</p></div></div>
              {summary.data ? <KeyValueStats data={summary.data} /> : <p className="muted">No summary available.</p>}
            </section>
            <section className="panel">
              <div className="panel-head"><div><h3>All invoices</h3></div></div>
              {invoices.data.length === 0 ? <p className="muted">No invoices yet.</p> : (
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>Invoice</th><th>Contract</th><th>Period</th><th>Total</th><th>Due</th><th>Status</th></tr></thead>
                    <tbody>
                      {invoices.data.map((i) => (
                        <tr key={i.id}>
                          <td><b>{i.invoice_number || `INV-${i.id}`}</b></td><td>#{i.contract_id}</td>
                          <td>{formatDate(i.period_start)} – {formatDate(i.period_end)}</td><td>{inr(i.total)}</td>
                          <td>{formatDate(i.due_date)}</td><td><StatusPill value={invoiceStatus(i)} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
            <section className="panel">
              <div className="panel-head"><div><h3>Payments</h3></div></div>
              {payments.data.length === 0 ? <p className="muted">No payments yet.</p> : (
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>When</th><th>Invoice</th><th>Provider</th><th>Amount</th><th>Status</th></tr></thead>
                    <tbody>
                      {payments.data.map((p) => (
                        <tr key={p.id}>
                          <td>{formatDateTime(p.created_at)}</td><td>{p.invoice_number || `#${p.invoice_id}`}</td>
                          <td>{p.provider}</td><td>{inr(p.amount)}</td><td><StatusPill value={p.status} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </Async>
    </>
  );
}
