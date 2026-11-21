import type { ReactNode } from "react";

interface BadgeProps {
  className?: string;
  children: ReactNode;
}

export function Badge({
  className = "bg-gray-100 text-gray-700",
  children,
}: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium ${className}`}
    >
      {children}
    </span>
  );
}

/** Badge de transparence : la donnée affichée est SIMULÉE*/
export function SimulatedBadge() {
  return (
    <span
      className="inline-flex items-center rounded-full border border-dashed border-amber-400 bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800"
      title="Ces données sont générées pour la démonstration : aucune connexion à un opérateur réel."
    >
      Données simulées
    </span>
  );
}
