import { CheckCircle2 } from 'lucide-react';
import { useToast } from '../../context/ToastContext';

export default function Toast() {
  const { toast } = useToast();
  if (!toast) return null;
  return <div className="toast" role="status"><CheckCircle2 size={17} />{toast}</div>;
}
