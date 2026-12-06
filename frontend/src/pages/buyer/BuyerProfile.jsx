import Field from '../../components/ui/Field';
import PageHeader from '../../components/ui/PageHeader';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { profileApi } from '../../services/endpoints';
import { readForm } from '../../utils/format';
import { BUYER_TYPES } from '../auth/Register';

export default function BuyerProfile() {
  const { user, setUser } = useAuth();
  const { notify } = useToast();
  const b = user.buyer_profile;

  const save = async (e) => {
    e.preventDefault();
    const f = readForm(e);
    try {
      setUser(await profileApi.updateBuyer({
        org_name: f.org_name.trim(),
        buyer_type: f.buyer_type,
        annual_demand_kwh: Number(f.annual_demand_kwh),
        max_price_per_kwh: Number(f.max_price_per_kwh),
        city: f.city.trim(),
      }));
      notify('Consumption profile saved');
    } catch (err) {
      notify(err.message);
    }
  };

  return (
    <>
      <PageHeader title="Consumption Profile" subtitle="Tell us how your organisation uses electricity. Recommendations use this." />
      <section className="panel form-panel">
        <h3>Consumption profile</h3>
        <form onSubmit={save}>
          <div className="form-grid">
            <Field label="Organisation name" name="org_name" minLength={2} defaultValue={b?.org_name} />
            <Field label="Organisation type" name="buyer_type" defaultValue={b?.buyer_type} options={BUYER_TYPES} />
            <Field label="City" name="city" defaultValue={b?.city} />
            <Field label="Annual demand (kWh)" name="annual_demand_kwh" type="number" min="1" step="any" defaultValue={b?.annual_demand_kwh} />
            <Field label="Max price (₹ per kWh)" name="max_price_per_kwh" type="number" min="0.01" step="0.01" defaultValue={b?.max_price_per_kwh} />
          </div>
          <button type="submit" className="btn primary">Save profile</button>
        </form>
      </section>
    </>
  );
}
