import { useNavigate } from 'react-router-dom';
import PlantForm from '../../components/PlantForm';
import PageHeader from '../../components/ui/PageHeader';
import { useToast } from '../../context/ToastContext';
import { plantsApi } from '../../services/endpoints';

export default function RegisterPlant() {
  const { notify } = useToast();
  const navigate = useNavigate();

  const create = async (payload) => {
    try {
      await plantsApi.create(payload);
      notify('Plant registered');
      navigate('/seller/plants');
      return true;
    } catch (e) {
      notify(e.message);
      return false;
    }
  };

  return (
    <>
      <PageHeader title="Register Plant" subtitle="Add your installation so buyers can find it." />
      <section className="panel form-panel">
        <h3>Register a solar plant</h3>
        <p>Set your asking price per kWh. You can change it later under Listings &amp; Pricing.</p>
        <PlantForm onSubmit={create} />
      </section>
    </>
  );
}
