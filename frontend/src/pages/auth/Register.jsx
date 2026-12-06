import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import Field from '../../components/ui/Field';
import { useAuth } from '../../context/AuthContext';
import { orNull, readForm } from '../../utils/format';
import AuthShell from './AuthShell';

export const BUYER_TYPES = ['factory', 'mall', 'hostel', 'office', 'other'];
export const PHONE_PATTERN = '^\\+?[0-9]{10,13}$';

export default function Register() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [role, setRole] = useState('seller');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={`/${user.role}`} replace />;

  const submit = async (e) => {
    e.preventDefault();
    const f = readForm(e);
    const common = { email: f.email.trim().toLowerCase(), full_name: f.full_name.trim(), password: f.password, phone: orNull(f.phone) };
    const payload = role === 'seller'
      ? { ...common, company_name: f.company_name.trim(), gst_number: orNull(f.gst_number), city: f.city.trim() }
      : {
          ...common,
          org_name: f.org_name.trim(),
          buyer_type: f.buyer_type,
          annual_demand_kwh: Number(f.annual_demand_kwh),
          max_price_per_kwh: Number(f.max_price_per_kwh),
          city: f.city.trim(),
        };
    setBusy(true);
    setError('');
    try {
      const me = await register(role, payload);
      navigate(`/${me.role}`, { replace: true });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <AuthShell
      title="Create your account"
      subtitle="Choose how you will use GridWeave."
      footer={<>Already registered? <Link to="/login">Log in</Link></>}
    >
      <div className="seg" role="tablist">
        <button type="button" className={role === 'seller' ? 'on' : ''} onClick={() => setRole('seller')}>I own a solar plant</button>
        <button type="button" className={role === 'buyer' ? 'on' : ''} onClick={() => setRole('buyer')}>I buy energy</button>
      </div>
      <form onSubmit={submit} key={role}>
        <div className="form-stack">
          <Field label="Full name" name="full_name" minLength={2} />
          <Field label="Email" name="email" type="email" autoComplete="username" />
          <Field label="Password (min. 8 characters)" name="password" type="password" minLength={8} autoComplete="new-password" />
          <Field label="Phone (optional)" name="phone" required={false} pattern={PHONE_PATTERN} title="10 to 13 digits, optional + at the start" placeholder="+919876543210" />
          {role === 'seller' ? (
            <>
              <Field label="Company name" name="company_name" minLength={2} />
              <Field label="GST number (optional)" name="gst_number" required={false} maxLength={20} />
              <Field label="City" name="city" />
            </>
          ) : (
            <>
              <Field label="Organisation name" name="org_name" minLength={2} />
              <Field label="Organisation type" name="buyer_type" options={BUYER_TYPES} />
              <Field label="Annual demand (kWh)" name="annual_demand_kwh" type="number" min="1" step="any" placeholder="240000" />
              <Field label="Max price you will pay (₹ per kWh)" name="max_price_per_kwh" type="number" min="0.01" step="0.01" placeholder="5.00" />
              <Field label="City" name="city" />
            </>
          )}
        </div>
        {error && <div className="error-box" role="alert">{error}</div>}
        <button type="submit" className="btn primary full" disabled={busy}>{busy ? 'Creating account…' : 'Create account'}</button>
      </form>
    </AuthShell>
  );
}
