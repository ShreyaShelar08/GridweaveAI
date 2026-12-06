import { MapPin, Sun } from 'lucide-react';
import { capacityLabel } from '../utils/format';

// One marketplace card for a plant (PlantOut).
export default function ListingCard({ plant, onPropose, proposed }) {
  return (
    <div className="listing-card">
      <div className="listing-top">
        <div className="solar-icon"><Sun /></div>
        <span className="pill green">Listed</span>
      </div>
      <h3>{plant.name}</h3>
      <p><MapPin size={14} /> {[plant.city, plant.state].filter(Boolean).join(', ')}</p>
      <div className="listing-price">₹{Number(plant.ask_price_per_kwh).toFixed(2)}<small>/ kWh</small></div>
      <div className="listing-details">
        <span>Capacity <b>{capacityLabel(plant.capacity_kw)}</b></span>
      </div>
      {plant.match != null && (
        <div className="match">
          <b>{plant.match}% match</b>
          <small>{plant.reasons?.length ? plant.reasons.join(' · ') : 'Suggested for your profile'}</small>
        </div>
      )}
      <button type="button" className="btn primary full" disabled={proposed} onClick={() => onPropose(plant)}>
        {proposed ? 'Contract in progress' : 'Propose contract'}
      </button>
    </div>
  );
}
