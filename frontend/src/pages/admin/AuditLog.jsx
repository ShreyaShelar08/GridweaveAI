import { useState } from 'react';
import { RefreshCw } from 'lucide-react';
import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import StatusPill from '../../components/ui/StatusPill';
import { useResource } from '../../hooks/useResource';
import { adminApi, health } from '../../services/endpoints';
import { formatDateTime } from '../../utils/format';

export default function AuditLog() {
  const [action, setAction] = useState('');
  const [applied, setApplied] = useState('');
  const logs = useResource(() => adminApi.audit({ action: applied, limit: 200 }), [applied]);
  const status = useResource(() => health().then(() => 'active').catch(() => 'failed'));

  return (
    <>
      <PageHeader
        title="Audit Log & Health"
        subtitle="Security-relevant events recorded by the backend."
        actions={<button type="button" className="btn ghost" onClick={() => { logs.reload(); status.reload(); }}><RefreshCw size={16} /> Refresh</button>}
      />
      <section className="panel">
        <div className="health-row"><span>Backend and database (/health)</span><StatusPill value={status.data || 'created'} /></div>
      </section>
      <section className="panel">
        <form className="toolbar" onSubmit={(e) => { e.preventDefault(); setApplied(action.trim()); }}>
          <div className="search"><input value={action} onChange={(e) => setAction(e.target.value)} placeholder="Filter by action, e.g. login" aria-label="Filter by action" /></div>
          <button type="submit" className="btn ghost">Filter</button>
        </form>
        <Async res={logs}>
          {(data) => data.length === 0 ? <p className="muted">No events.</p> : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>When</th><th>User</th><th>Action</th><th>Detail</th><th>IP</th></tr></thead>
                <tbody>
                  {data.map((l) => (
                    <tr key={l.id}><td>{formatDateTime(l.created_at)}</td><td>{l.user_id ?? '—'}</td><td><b>{l.action}</b></td><td>{l.detail}</td><td>{l.ip || '—'}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Async>
      </section>
    </>
  );
}
