import Async from '../../components/ui/Async';
import PageHeader from '../../components/ui/PageHeader';
import StatusPill from '../../components/ui/StatusPill';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { useResource } from '../../hooks/useResource';
import { adminApi } from '../../services/endpoints';

export default function UserManagement() {
  const { user: me } = useAuth();
  const { notify } = useToast();
  const users = useResource(() => adminApi.users());

  const run = async (fn, message) => {
    try { await fn(); notify(message); users.reload(); } catch (e) { notify(e.message); }
  };

  return (
    <>
      <PageHeader title="User Management" subtitle="Suspend or reactivate accounts and unlock locked logins." />
      <section className="panel">
        <Async res={users}>
          {(data) => (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Action</th></tr></thead>
                <tbody>
                  {data.map((u) => (
                    <tr key={u.id}>
                      <td><b>{u.full_name}</b></td><td>{u.email}</td><td>{u.role}</td>
                      <td><StatusPill value={u.is_active ? 'active' : 'suspended'} /></td>
                      <td>
                        <div className="row-actions">
                          {u.id !== me.id && (u.is_active
                            ? <button type="button" className="btn ghost small" onClick={() => run(() => adminApi.setActive(u.id, false), `${u.full_name} suspended`)}>Suspend</button>
                            : <button type="button" className="btn primary small" onClick={() => run(() => adminApi.setActive(u.id, true), `${u.full_name} reactivated`)}>Reactivate</button>)}
                          <button type="button" className="text-btn" onClick={() => run(() => adminApi.unlock(u.id), `${u.full_name} unlocked`)}>Unlock login</button>
                        </div>
                      </td>
                    </tr>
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
