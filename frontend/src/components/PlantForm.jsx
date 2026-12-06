import { useState } from 'react';
import { MapPin } from 'lucide-react';
import Field from './ui/Field';
import { readForm } from '../utils/format';

// Field names match the backend's PlantCreate schema.
export default function PlantForm({ onSubmit }) {
  const [coords, setCoords] = useState({ latitude: '', longitude: '' });
  const [hint, setHint] = useState('');

  const locate = () => {
    if (!navigator.geolocation) return setHint('Your browser does not support location.');
    setHint('Finding your location…');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({ latitude: pos.coords.latitude.toFixed(6), longitude: pos.coords.longitude.toFixed(6) });
        setHint('Location filled in. Check it matches your plant.');
      },
      () => setHint('Could not get your location. Type the coordinates instead.'),
    );
  };

  const handle = async (e) => {
    e.preventDefault();
    const f = readForm(e);
    const ok = await onSubmit({
      name: f.name.trim(),
      capacity_kw: Number(f.capacity_kw),
      latitude: Number(f.latitude),
      longitude: Number(f.longitude),
      city: f.city.trim(),
      state: f.state.trim() || 'Maharashtra',
      ask_price_per_kwh: Number(f.ask_price_per_kwh),
    });
    if (ok) setCoords({ latitude: '', longitude: '' });
  };

  const setCoord = (key) => (e) => setCoords((c) => ({ ...c, [key]: e.target.value }));

  return (
    <form onSubmit={handle}>
      <div className="form-grid">
        <Field label="Plant name" name="name" minLength={2} placeholder="e.g. Sunrise Solar Farm" />
        <Field label="Capacity (kW)" name="capacity_kw" type="number" min="0.1" step="any" placeholder="500" />
        <Field label="City" name="city" placeholder="Nashik" />
        <Field label="State" name="state" defaultValue="Maharashtra" />
        <Field label="Latitude" name="latitude" type="number" min="-90" max="90" step="any" placeholder="19.9975"
          value={coords.latitude} onChange={setCoord('latitude')} />
        <Field label="Longitude" name="longitude" type="number" min="-180" max="180" step="any" placeholder="73.7898"
          value={coords.longitude} onChange={setCoord('longitude')} />
        <Field label="Asking price (₹ per kWh)" name="ask_price_per_kwh" type="number" min="0.01" step="0.01" placeholder="3.85" />
      </div>
      <div className="form-note">
        <MapPin size={15} /> Coordinates are used for forecasting and matching.
        <button type="button" className="text-btn" onClick={locate}>Use my current location</button>
        {hint && <span className="muted"> {hint}</span>}
      </div>
      <button type="submit" className="btn primary">Register plant</button>
    </form>
  );
}
