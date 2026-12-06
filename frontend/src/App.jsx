import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/layout/Layout';
import RequireRole from './components/RequireRole';
import { ROLE_LIST } from './config/roles';
import { useAuth } from './context/AuthContext';
import Login from './pages/auth/Login';
import Register from './pages/auth/Register';
import Settings from './pages/shared/Settings';
import { NAV } from './routes';

function Home() {
  const { user, loading } = useAuth();
  if (loading) return null;
  return <Navigate to={user ? `/${user.role}` : '/login'} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      {ROLE_LIST.map(({ slug }) => (
        <Route key={slug} path={slug} element={<RequireRole role={slug}><Layout role={slug} /></RequireRole>}>
          {NAV[slug].map((item) =>
            item.path === ''
              ? <Route key="home" index element={item.element} />
              : <Route key={item.path} path={item.path} element={item.element} />,
          )}
          <Route path="settings" element={<Settings />} />
          <Route path="*" element={<Navigate to={`/${slug}`} replace />} />
        </Route>
      ))}
      <Route path="*" element={<Home />} />
    </Routes>
  );
}
