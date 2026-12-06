import { useEffect, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { RoleContext } from '../../context/RoleContext';
import { NAV } from '../../routes';
import Toast from '../ui/Toast';
import Sidebar from './Sidebar';
import Topbar from './Topbar';

export default function Layout({ role }) {
  const [collapsed, setCollapsed] = useState(false); // desktop: icons only
  const [mobileOpen, setMobileOpen] = useState(false); // phone: slide-in drawer
  const { pathname } = useLocation();

  useEffect(() => setMobileOpen(false), [pathname]);

  const items = NAV[role];
  const base = `/${role}`;
  const clean = pathname.replace(/\/$/, '');
  const current = items.find((i) => clean === (i.path ? `${base}/${i.path}` : base));
  const title = clean === `${base}/settings` ? 'Profile & Settings' : current?.title || current?.label || '';

  const toggleMenu = () => {
    if (window.matchMedia('(max-width: 720px)').matches) setMobileOpen((o) => !o);
    else setCollapsed((c) => !c);
  };

  return (
    <RoleContext.Provider value={role}>
      <div className="app">
        <Sidebar role={role} items={items} collapsed={collapsed} open={mobileOpen} onClose={() => setMobileOpen(false)} />
        <main className="main">
          <Topbar role={role} title={title} onMenu={toggleMenu} />
          <div className="content">
            <Outlet />
            <footer>© 2026 GridWeave · Renewable energy, woven together <span>Prototype · Demo data</span></footer>
          </div>
        </main>
        {mobileOpen && <div className="backdrop" onClick={() => setMobileOpen(false)} />}
        <Toast />
      </div>
    </RoleContext.Provider>
  );
}
