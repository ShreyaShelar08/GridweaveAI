import { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import Field from '../../components/ui/Field';
import { useAuth } from '../../context/AuthContext';
import { readForm } from '../../utils/format';
import AuthShell from './AuthShell';

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={`/${user.role}`} replace />;

  const submit = async (e) => {
    e.preventDefault();
    const { email, password } = readForm(e);
    setBusy(true);
    setError('');
    try {
      const me = await login(email, password);
      const from = location.state?.from;
      navigate(from && from.startsWith(`/${me.role}`) ? from : `/${me.role}`, { replace: true });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <AuthShell
      title="Welcome back"
      subtitle="Log in to your GridWeave account."
      footer={<>New to GridWeave? <Link to="/register">Create an account</Link></>}
    >
      <form onSubmit={submit}>
        <div className="form-stack">
          <Field label="Email" name="email" type="email" autoComplete="username" />
          <Field label="Password" name="password" type="password" autoComplete="current-password" />
        </div>
        {error && <div className="error-box" role="alert">{error}</div>}
        <button type="submit" className="btn primary full" disabled={busy}>{busy ? 'Logging in…' : 'Log in'}</button>
      </form>
    </AuthShell>
  );
}
