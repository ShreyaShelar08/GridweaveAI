import { CircleHelp } from 'lucide-react';

export default function EmptyState({ title, text, children }) {
  return (
    <div className="empty">
      <CircleHelp size={30} />
      <h3>{title}</h3>
      <p>{text}</p>
      {children}
    </div>
  );
}
