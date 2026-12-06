import { Sun } from 'lucide-react';
import { capacityLabel } from '../utils/format';
import StatusPill from './ui/StatusPill';

export default function PlantTable({ data }) {
  if (!data.length) return <p className="muted">No plants yet.</p>;
  return (
    <div className="table-wrap">
      <table>
        <thead><tr><th>Plant</th><th>Location</th><th>Capacity</th><th>Ask price</th><th>Status</th></tr></thead>
        <tbody>
          {data.map((p) => (
            <tr key={p.id}>
              <td><div className="plant-name"><span className="solar-icon small"><Sun size={16} /></span><b>{p.name}</b></div></td>
              <td>{[p.city, p.state].filter(Boolean).join(', ')}</td>
              <td>{capacityLabel(p.capacity_kw)}</td>
              <td>₹{Number(p.ask_price_per_kwh).toFixed(2)}/kWh</td>
              <td><StatusPill value={p.status} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
