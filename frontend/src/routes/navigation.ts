import type { Role } from "../types";

export interface NavItem {
  to: string;
  label: string;
  roles: Role[];
}

export const NAV_ITEMS: NavItem[] = [
  { to: "/app/dashboard", label: "Tableau de bord", roles: ["client", "agent", "admin"] },

  // --- Espace client ---
  { to: "/app/plans", label: "Forfaits", roles: ["client"] },
  { to: "/app/usage", label: "Consommation", roles: ["client"] },
  { to: "/app/invoices", label: "Factures", roles: ["client"] },
  { to: "/app/tickets", label: "Mes réclamations", roles: ["client"] },
  { to: "/app/chat", label: "Assistant IA", roles: ["client"] },

  // --- Personnel (agent + admin) ---
  { to: "/app/tickets", label: "Tickets", roles: ["agent", "admin"] },

  // --- Administration ---
  { to: "/app/admin/users", label: "Utilisateurs", roles: ["admin"] },
  { to: "/app/admin/plans", label: "Gestion des forfaits", roles: ["admin"] },
  { to: "/app/admin/stats", label: "Statistiques", roles: ["admin"] },
    { to: "/app/admin/knowledge", label: "Base de connaissances", roles: ["admin"] },

  { to: "/app/profile", label: "Mon profil", roles: ["client", "agent", "admin"] },
];
