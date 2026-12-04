interface StatusBadgeProps {
  tone: "success" | "warning" | "error" | "neutral";
  label: string;
}

export function StatusBadge({ tone, label }: StatusBadgeProps) {
  return <span className={`fb-badge fb-badge--${tone}`}>{label}</span>;
}

