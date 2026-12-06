import { createContext, useContext, useEffect, useState } from 'react';
import { tokens } from '../services/api';
import { authApi } from '../services/endpoints';

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null); // MeOut from GET /auth/me
  const [loading, setLoading] = useState(Boolean(tokens.get()));

  // Restore the session after a page refresh
  useEffect(() => {
    if (!tokens.get()) return;
    authApi.me().then(setUser).catch(() => tokens.clear()).finally(() => setLoading(false));
  }, []);

  // api.js fires this when the refresh token no longer works
  useEffect(() => {
    const onLogout = () => setUser(null);
    window.addEventListener('gw:logout', onLogout);
    return () => window.removeEventListener('gw:logout', onLogout);
  }, []);

  const login = async (email, password) => {
    tokens.set(await authApi.login(email.trim().toLowerCase(), password));
    try {
      const me = await authApi.me();
      setUser(me);
      return me;
    } catch (e) {
      tokens.clear();
      throw e;
    }
  };

  const register = async (role, data) => {
    await (role === 'seller' ? authApi.registerSeller(data) : authApi.registerBuyer(data));
    return login(data.email, data.password);
  };

  const logout = async () => {
    try { await authApi.logout(tokens.get()?.refresh_token); } catch { /* ignore */ }
    tokens.clear();
    setUser(null);
  };

  return <AuthContext.Provider value={{ user, setUser, loading, login, register, logout }}>{children}</AuthContext.Provider>;
}
