// Low-level HTTP client for Srushti's FastAPI backend.
// - adds the Bearer token to every request
// - on 401 it refreshes the token ONCE (her refresh tokens rotate) and retries
// - turns FastAPI error bodies into readable messages
const BASE = import.meta.env.VITE_API_URL ?? '/api';
const KEY = 'gw_tokens';

export const tokens = {
  get: () => {
    try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch { return null; }
  },
  set: (t) => localStorage.setItem(KEY, JSON.stringify(t)),
  clear: () => localStorage.removeItem(KEY),
};

function errorMessage(body, status) {
  const d = body?.detail;
  if (Array.isArray(d)) {
    return d
      .map((e) => {
        const field = (e.loc || []).filter((x) => x !== 'body' && x !== 'query').join('.');
        const msg = String(e.msg || '').replace(/^Value error,\s*/i, '');
        return field ? `${field}: ${msg}` : msg;
      })
      .join('; ');
  }
  if (typeof d === 'string') return d;
  return `Request failed (HTTP ${status})`;
}

let refreshing = null; // only one refresh at a time, otherwise the rotating token gets revoked
function refresh() {
  const t = tokens.get();
  if (!t?.refresh_token) return Promise.reject(new Error('No refresh token'));
  refreshing ??= fetch(`${BASE}/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: t.refresh_token }),
  })
    .then(async (r) => {
      if (!r.ok) throw new Error('Session expired');
      tokens.set(await r.json());
    })
    .finally(() => { refreshing = null; });
  return refreshing;
}

// Returns the raw Response (used directly for file downloads).
async function raw(path, { method = 'GET', json, form, auth = true } = {}) {
  const send = () => {
    const headers = {};
    let body;
    if (form) {
      headers['Content-Type'] = 'application/x-www-form-urlencoded';
      body = new URLSearchParams(form).toString();
    } else if (json !== undefined) {
      headers['Content-Type'] = 'application/json';
      body = JSON.stringify(json);
    }
    const t = tokens.get();
    if (auth && t) headers.Authorization = `Bearer ${t.access_token}`;
    return fetch(`${BASE}${path}`, { method, headers, body });
  };

  let res;
  try {
    res = await send();
  } catch {
    throw new Error('Cannot reach the server. Is the backend running on port 8000?');
  }

  if (res.status === 401 && auth && tokens.get()) {
    try {
      await refresh();
      res = await send();
    } catch {
      tokens.clear();
      window.dispatchEvent(new Event('gw:logout'));
    }
  }

  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(errorMessage(body, res.status));
  }
  return res;
}

export async function api(path, opts) {
  const res = await raw(path, opts);
  const text = await res.text();
  return text ? JSON.parse(text) : null;
}

// Download a protected file (invoice PDF, CSV report...) and save it in the browser.
export async function download(path, filename) {
  const res = await raw(path);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
