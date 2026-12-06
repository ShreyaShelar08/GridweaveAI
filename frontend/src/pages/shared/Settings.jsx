import { useState } from 'react';
import Field from '../../components/ui/Field';
import PageHeader from '../../components/ui/PageHeader';
import { useAuth } from '../../context/AuthContext';
import { useRole } from '../../context/RoleContext';
import { useToast } from '../../context/ToastContext';
import { authApi, profileApi } from '../../services/endpoints';
import { orNull, readForm } from '../../utils/format';

const PHONE_PATTERN = '^\\+?[0-9]{10,13}$';

export default function Settings() {
  const role = useRole();
  const { user, setUser, logout } = useAuth();
  const { notify } = useToast();
  const [busy, setBusy] = useState(false);

  const saveProfile = async (e) => {
    e.preventDefault();
    const f = readForm(e);
    const body = { full_name: f.full_name.trim(), phone: orNull(f.phone) };
    setBusy(true);
    try {
      if (role === 'seller') setUser(await profileApi.updateSeller({ ...body, company_name: f.company_name.trim(), gst_number: orNull(f.gst_number), city: f.city.trim() }));
      else if (role === 'buyer') setUser(await profileApi.updateBuyer(body));
      else notify('Admin profile changes are not supported by the backend');
      if (role !== 'admin') notify('Profile saved');
    } catch (err) {
      notify(err.message);
    }
    setBusy(false);
  };

  const changePassword = async (e) => {
    e.preventDefault();
    const f = readForm(e);
    try {
      await authApi.changePassword({ current_password: f.current_password, new_password: f.new_password });
      notify('Password changed. Other devices were logged out.');
      e.target.reset();
    } catch (err) {
      notify(err.message);
    }
  };

  const logoutAll = async () => {
    try { await authApi.logoutAll(); notify('Logged out everywhere. Please log in again.'); await logout(); }
    catch (err) { notify(err.message); }
  };

  const sp = user.seller_profile;
  return (
    <>
      <PageHeader title="Profile & Settings" subtitle="Update your account details." />
      <section className="panel form-panel">
        <h3>Account</h3>
        <p>{user.email}</p>
        <form onSubmit={saveProfile}>
          <div className="form-grid">
            <Field label="Full name" name="full_name" minLength={2} defaultValue={user.full_name} />
            <Field label="Phone" name="phone" required={false} pattern={PHONE_PATTERN} title="10 to 13 digits" defaultValue={user.phone || ''} />
            {role === 'seller' && (
              <>
                <Field label="Company name" name="company_name" minLength={2} defaultValue={sp?.company_name || ''} />
                <Field label="GST number" name="gst_number" required={false} maxLength={20} defaultValue={sp?.gst_number || ''} />
                <Field label="City" name="city" defaultValue={sp?.city || ''} />
              </>
            )}
          </div>
          <button type="submit" className="btn primary" disabled={busy}>Save changes</button>
        </form>
      </section>
      <section className="panel form-panel">
        <h3>Security</h3>
        <form onSubmit={changePassword}>
          <div className="form-grid">
            <Field label="Current password" name="current_password" type="password" autoComplete="current-password" />
            <Field label="New password (min. 8 characters)" name="new_password" type="password" minLength={8} autoComplete="new-password" />
          </div>
          <div className="row-actions">
            <button type="submit" className="btn primary">Change password</button>
            <button type="button" className="btn ghost" onClick={logoutAll}>Log out of all devices</button>
          </div>
        </form>
      </section>
    </>
  );
}
