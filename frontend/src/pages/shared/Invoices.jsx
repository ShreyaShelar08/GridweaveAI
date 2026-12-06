import { useState } from 'react';
import { Download, FileDown } from 'lucide-react';
import Async from '../../components/ui/Async';
import Field from '../../components/ui/Field';
import PageHeader from '../../components/ui/PageHeader';
import StatusPill from '../../components/ui/StatusPill';
import { useRole } from '../../context/RoleContext';
import { useToast } from '../../context/ToastContext';
import { useLookups } from '../../hooks/useLookups';
import { combine, useResource } from '../../hooks/useResource';
import { billingApi, contractsApi } from '../../services/endpoints';
import { downloadCsv, formatDate, inr, isoDate, kwh, readForm } from '../../utils/format';

export const invoiceStatus = (i) => (i.status === 'issued' && i.is_overdue ? 'overdue' : i.status);
const label = (i) => i.invoice_number || `INV-${i.id}`;

// Seller: "Earnings & Invoices" (can generate invoices). Buyer: "Invoices".
export default function Invoices() {
  const role = useRole();
  const { notify } = useToast();
  const invoices = useResource(() => billingApi.invoices());
  const contracts = useResource(() => (role === 'seller' ? contractsApi.list() : Promise.resolve([])), [role]);
  const { plantName } = useLookups();
  const [busy, setBusy] = useState(false);

  const now = new Date();
  const lastMonthStart = new Date(now.getFullYear(), now.getMonth() - 1, 1);
  const lastMonthEnd = new Date(now.getFullYear(), now.getMonth(), 0);

  const generate = async (e) => {
    e.preventDefault();
    const f = readForm(e);
    setBusy(true);
    try {
      await billingApi.generate({ contract_id: Number(f.contract_id), period_start: f.period_start, period_end: f.period_end });
      notify('Invoice generated');
      invoices.reload();
    } catch (err) {
      notify(err.message);
    }
    setBusy(false);
  };

  const pdf = async (i) => {
    try { await billingApi.downloadInvoicePdf(i.id, label(i)); } catch (e) { notify(e.message); }
  };

  const rows = invoices.data || [];
  const paid = rows.filter((i) => i.status === 'paid').reduce((s, i) => s + Number(i.total), 0);
  const due = rows.filter((i) => i.status === 'issued').reduce((s, i) => s + Number(i.total), 0);

  const exportCsv = () =>
    downloadCsv('invoices.csv', [
      ['Invoice', 'Contract', 'From', 'To', 'kWh', 'Subtotal', 'Tax', 'Total', 'Due date', 'Status'],
      ...rows.map((i) => [label(i), i.contract_id, i.period_start, i.period_end, i.kwh_billed, i.subtotal, i.tax_amount, i.total, i.due_date, invoiceStatus(i)]),
    ]);

  const active = (contracts.data || []).filter((c) => c.status === 'active');

  return (
    <>
      <PageHeader
        title={role === 'seller' ? 'Earnings & Invoices' : 'Invoices'}
        subtitle="Invoice and billing history."
        actions={<button type="button" className="btn ghost" onClick={exportCsv} disabled={!invoices.data}><Download size={16} /> Export CSV</button>}
      />

      {role === 'seller' && (
        <section className="panel form-panel">
          <h3>Generate an invoice</h3>
          <p>Billed amount = energy delivered in the period (from readings) × contract price, plus tax. Overlapping periods are blocked.</p>
          <Async res={combine(contracts)}>
            {() => active.length === 0 ? <p className="muted">You need an active contract before you can invoice.</p> : (
              <form onSubmit={generate}>
                <div className="form-grid">
                  <Field label="Contract" name="contract_id" options={active.map((c) => ({ value: c.id, label: `#${c.id} · ${plantName(c.plant_id)} · ${kwh(c.monthly_kwh)}/mo` }))} />
                  <Field label="Period start" name="period_start" type="date" defaultValue={isoDate(lastMonthStart)} />
                  <Field label="Period end" name="period_end" type="date" defaultValue={isoDate(lastMonthEnd)} />
                </div>
                <button type="submit" className="btn primary" disabled={busy}>{busy ? 'Generating…' : 'Generate invoice'}</button>
              </form>
            )}
          </Async>
        </section>
      )}

      <section className="panel">
        <Async res={invoices}>
          {(data) => (
            <>
              <div className="panel-head"><div>
                <h3>{role === 'seller' ? `Received ${inr(paid)} · Awaiting ${inr(due)}` : `Paid ${inr(paid)} · Due ${inr(due)}`}</h3>
                <p>Download the PDF of any invoice.</p>
              </div></div>
              {data.length === 0 ? <p className="muted">No invoices yet.</p> : (
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>Invoice</th><th>Period</th><th>Energy</th><th>Total (incl. tax)</th><th>Due date</th><th>Status</th><th /></tr></thead>
                    <tbody>
                      {data.map((i) => (
                        <tr key={i.id}>
                          <td><b>{label(i)}</b><br /><small className="muted">Contract #{i.contract_id}</small></td>
                          <td>{formatDate(i.period_start)} – {formatDate(i.period_end)}</td>
                          <td>{kwh(i.kwh_billed)}</td>
                          <td>{inr(i.total)}<br /><small className="muted">tax {inr(i.tax_amount)}</small></td>
                          <td>{formatDate(i.due_date)}</td>
                          <td><StatusPill value={invoiceStatus(i)} /></td>
                          <td><button type="button" className="text-btn" onClick={() => pdf(i)}><FileDown size={14} /> PDF</button></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </Async>
      </section>
    </>
  );
}
