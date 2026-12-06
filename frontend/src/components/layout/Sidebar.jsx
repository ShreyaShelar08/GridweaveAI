import { Leaf, Settings, X } from 'lucide-react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { ROLES } from '../../config/roles';
import { initials } from '../../utils/format';

export default function Sidebar({ role, items, collapsed, open, onClose }) {
  const { user } = useAuth();
  const link = (path) => (path ? `/${role}/${path}` : `/${role}`);
  const navClass = ({ isActive }) => `nav-item ${isActive ? 'active' : ''}`;

  return (
    <aside className={`sidebar ${collapsed ? 'collapsed' : ''} ${open ? 'open' : ''}`}>
      <div className="brand">
        <div className="brandmark"><Leaf size={22} /></div>
        <div className="brand-text"><b>GridWeave</b><small>RENEWABLE ENERGY</small></div>
        <button type="button" className="mobile-close" onClick={onClose} aria-label="Close menu"><X /></button>
      </div>

      <div className="workspace-label">WORKSPACE</div>
      {items.map(({ path, label, icon: Icon }) => (
        <NavLink key={path || 'overview'} to={link(path)} end className={navClass} title={label}>
          <Icon size={18} /><span className="nav-label">{label}</span>
        </NavLink>
      ))}

      <div className="sidebar-bottom">
        <NavLink to={link('settings')} className={navClass} title="Profile & Settings">
          <Settings size={18} /><span className="nav-label">Profile &amp; Settings</span>
        </NavLink>
        <div className="user-mini">
          <div className="avatar">{initials(user?.full_name)}</div>
          <div className="user-text"><b>{user?.full_name}</b><small>{ROLES[role].label}</small></div>
        </div>
      </div>
    </aside>
  );
}
