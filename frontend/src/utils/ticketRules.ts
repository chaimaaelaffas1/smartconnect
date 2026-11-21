import type { Role, TicketStatus } from "../types";

export interface StatusAction {
  to: TicketStatus;
  label: string;
  roles: Role[];
  variant: "primary" | "secondary" | "danger";
}

const STAFF: Role[] = ["agent", "admin"];
const EVERYONE: Role[] = ["client", "agent", "admin"];

// Transitions proposées depuis chaque statut
const ACTIONS: Record<TicketStatus, StatusAction[]> = {
  open: [{ to: "in_progress", label: "Prendre en charge", roles: STAFF, variant: "primary" }],
  in_progress: [
    { to: "waiting_customer", label: "Demander une information", roles: STAFF, variant: "secondary" },
    { to: "resolved", label: "Marquer comme résolu", roles: STAFF, variant: "primary" },
  ],
  // Le client n'a pas de bouton ici : répondre par message relance automatiquement le ticket.
  waiting_customer: [
    { to: "in_progress", label: "Reprendre le traitement", roles: STAFF, variant: "secondary" },
  ],
  resolved: [
    { to: "in_progress", label: "Rouvrir", roles: EVERYONE, variant: "secondary" },
    { to: "closed", label: "Clôturer", roles: EVERYONE, variant: "primary" },
  ],
  closed: [],
};

export function getStatusActions(status: TicketStatus, role: Role): StatusAction[] {
  return ACTIONS[status].filter((action) => action.roles.includes(role));
}

export function isStaffRole(role: Role | undefined): boolean {
  return role === "agent" || role === "admin";
}
