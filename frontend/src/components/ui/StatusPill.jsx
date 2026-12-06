import { titleCase } from '../../utils/format';

const COLORS = {
  active: 'green', paid: 'green', listed: 'green', succeeded: 'green', healthy: 'green',
  proposed: 'amber', negotiating: 'amber', issued: 'amber', created: 'amber',
  rejected: 'red', failed: 'red', overdue: 'red', suspended: 'red',
  terminated: 'gray', unlisted: 'gray',
};

export default function StatusPill({ value }) {
  const v = String(value || '').toLowerCase();
  return <span className={`pill ${COLORS[v] || 'gray'}`}>{titleCase(v)}</span>;
}
