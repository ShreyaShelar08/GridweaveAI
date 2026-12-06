import { useEffect, useState } from 'react';
import { LogOut, Menu } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { ROLES } from '../../config/roles';
import { health } from '../../services/endpoints';
import { initials } from '../../utils/format';

function ApiStatus() {
  const [online, setOnline] = useState(null);
  useEffect(() => {
    let alive = true;
    health().then(() => alive && setOnline(true)).catch(() => alive && setOnline(false));
    return () => { alive = false; };
  }, []);
  if (online === null) return null;
  return (
    <span className={`api-status ${online ? 'on' : 'off'}`} title={online ? 'Backend and database reachable' : 'Backend not reachable'}>
      <i /> {online ? 'API online' : 'API offline'}
    </span>
  );
}

export default function Topbar({ role, title, onMenu }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const signOut = async () => { await logout(); navigate('/login', { replace: true }); };

  return (
    <header className="topbar">
      <button type="button" className="icon-btn" onClick={onMenu} aria-label="Toggle menu"><Menu size={19} /></button>
      <div className="crumb">Workspace <span>/</span> <b>{title}</b></div>
      <div className="top-actions">
        <ApiStatus />
        <span className="pill green">{ROLES[role].label}</span>
        <button type="button" className="btn ghost small" onClick={signOut}><LogOut size={14} /> Log out</button>
        <div className="avatar">{initials(user?.full_name)}</div>
      </div>
    </header>
  );
}
