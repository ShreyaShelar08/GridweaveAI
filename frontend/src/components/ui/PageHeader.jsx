import { ROLES } from '../../config/roles';
import { useRole } from '../../context/RoleContext';

export default function PageHeader({ title, subtitle, actions }) {
  const role = useRole();
  return (
    <div className="page-head">
      <div>
        <div className="eyebrow">{ROLES[role].portal}</div>
        <h1>{title}</h1>
        <p>{subtitle || 'Manage your renewable energy activity from one place.'}</p>
      </div>
      {actions && <div className="head-buttons">{actions}</div>}
    </div>
  );
}
