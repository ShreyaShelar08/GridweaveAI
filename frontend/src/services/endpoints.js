// One named function per backend endpoint (see http://localhost:8000/docs).
// Pages never call fetch directly, they call these.
import { api, download } from './api';

const qs = (params = {}) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') p.set(k, v);
  });
  const s = p.toString();
  return s ? `?${s}` : '';
};

export const health = () => api('/health', { auth: false });

export const authApi = {
  login: (email, password) => api('/auth/login', { method: 'POST', form: { username: email, password }, auth: false }),
  registerSeller: (data) => api('/auth/register/seller', { method: 'POST', json: data, auth: false }),
  registerBuyer: (data) => api('/auth/register/buyer', { method: 'POST', json: data, auth: false }),
  me: () => api('/auth/me'),
  logout: (refresh_token) => api('/auth/logout', { method: 'POST', json: { refresh_token }, auth: false }),
  logoutAll: () => api('/auth/logout-all', { method: 'POST' }),
  changePassword: (data) => api('/auth/change-password', { method: 'POST', json: data }),
};

export const profileApi = {
  updateSeller: (data) => api('/profile/seller', { method: 'PATCH', json: data }),
  updateBuyer: (data) => api('/profile/buyer', { method: 'PATCH', json: data }),
};

export const plantsApi = {
  mine: () => api('/plants/mine'),
  marketplace: () => api('/plants/marketplace'),
  create: (data) => api('/plants', { method: 'POST', json: data }),
  update: (id, data) => api(`/plants/${id}`, { method: 'PATCH', json: data }),
};

export const buyersApi = {
  me: () => api('/buyers/me'),
  list: () => api('/buyers'),
};

export const contractsApi = {
  list: () => api('/contracts'),
  get: (id) => api(`/contracts/${id}`),
  create: (data) => api('/contracts', { method: 'POST', json: data }),
  negotiate: (id, data) => api(`/contracts/${id}/negotiate`, { method: 'POST', json: data }),
  accept: (id) => api(`/contracts/${id}/accept`, { method: 'POST' }),
  reject: (id) => api(`/contracts/${id}/reject`, { method: 'POST' }),
  terminate: (id) => api(`/contracts/${id}/terminate`, { method: 'POST' }),
};

export const readingsApi = {
  bulk: (items) => api('/readings/bulk', { method: 'POST', json: { items } }),
  forPlant: (plantId, params) => api(`/readings/plant/${plantId}${qs(params)}`),
};

export const billingApi = {
  invoices: () => api('/billing/invoices'),
  generate: (data) => api('/billing/generate', { method: 'POST', json: data }),
  pay: (invoiceId) => api(`/billing/invoices/${invoiceId}/pay`, { method: 'POST' }),
  confirm: (gatewayOrderId, outcome) =>
    api('/billing/payments/confirm', { method: 'POST', json: { gateway_order_id: gatewayOrderId, outcome } }),
  payments: () => api('/billing/payments'),
  downloadInvoicePdf: (id, name) => download(`/billing/invoices/${id}/pdf`, `${name}.pdf`),
  downloadReceipt: (id, name) => download(`/billing/payments/${id}/receipt`, `${name}.pdf`),
};

export const reportsApi = {
  summary: (params) => api(`/reports/summary${qs(params)}`),
  downloadInvoicesCsv: () => download('/reports/invoices.csv', 'invoices.csv'),
  downloadTransactionsCsv: () => download('/reports/transactions.csv', 'transactions.csv'),
  downloadInvoicesPdf: () => download('/reports/invoices.pdf', 'invoices-report.pdf'),
};

export const mlApi = {
  matches: () => api('/ml/matches'),
  forecast: (plantId, hours = 24) => api(`/ml/forecast/${plantId}${qs({ hours })}`),
  priceRecommendation: (plantId) => api(`/ml/price-recommendation/${plantId}`),
};

export const adminApi = {
  users: () => api('/admin/users'),
  setActive: (id, active) => api(`/admin/users/${id}/active${qs({ active })}`, { method: 'PATCH' }),
  unlock: (id) => api(`/admin/users/${id}/unlock`, { method: 'POST' }),
  audit: (params) => api(`/admin/audit-log${qs(params)}`),
  stats: () => api('/admin/stats'),
};
