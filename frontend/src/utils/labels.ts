import type {
  InvoiceStatus,
  Role,
  SubscriptionStatus,
  TicketCategory,
  TicketPriority,
  TicketStatus,
} from "../types";

export const ROLE_LABELS: Record<Role, string> = {
  client: "Client",
  agent: "Agent",
  admin: "Administrateur",
};

export const STATUS_LABELS: Record<TicketStatus, string> = {
  open: "Ouvert",
  in_progress: "En cours",
  waiting_customer: "En attente du client",
  resolved: "Résolu",
  closed: "Clôturé",
};

// Les classes Tailwind doivent apparaître EN ENTIER dans le code (jamais assemblées
// dynamiquement) pour que Tailwind les détecte.
export const STATUS_STYLES: Record<TicketStatus, string> = {
  open: "bg-blue-100 text-blue-800",
  in_progress: "bg-amber-100 text-amber-800",
  waiting_customer: "bg-purple-100 text-purple-800",
  resolved: "bg-green-100 text-green-800",
  closed: "bg-gray-200 text-gray-700",
};

export const PRIORITY_LABELS: Record<TicketPriority, string> = {
  low: "Basse",
  medium: "Moyenne",
  high: "Haute",
  urgent: "Urgente",
};

export const PRIORITY_STYLES: Record<TicketPriority, string> = {
  low: "bg-gray-100 text-gray-700",
  medium: "bg-sky-100 text-sky-800",
  high: "bg-orange-100 text-orange-800",
  urgent: "bg-red-100 text-red-800",
};

export const CATEGORY_LABELS: Record<TicketCategory, string> = {
  billing: "Facturation",
  mobile_network: "Réseau mobile",
  internet_fiber: "Internet / Fibre",
  plan_offer: "Forfait / Offre",
  sim_activation: "SIM / Activation",
  customer_service: "Service client",
  other: "Autre",
};

export const INVOICE_STATUS_LABELS: Record<InvoiceStatus, string> = {
  pending: "En attente",
  paid: "Payée",
  overdue: "En retard",
};

export const INVOICE_STATUS_STYLES: Record<InvoiceStatus, string> = {
  pending: "bg-amber-100 text-amber-800",
  paid: "bg-green-100 text-green-800",
  overdue: "bg-red-100 text-red-800",
};

export const SUBSCRIPTION_STATUS_LABELS: Record<SubscriptionStatus, string> = {
  active: "Active",
  suspended: "Suspendue",
  terminated: "Résiliée",
};

// Listes ordonnées (pour les menus déroulants), déduites des dictionnaires
export const TICKET_STATUSES = Object.keys(STATUS_LABELS) as TicketStatus[];
export const TICKET_PRIORITIES = Object.keys(PRIORITY_LABELS) as TicketPriority[];
export const TICKET_CATEGORIES = Object.keys(CATEGORY_LABELS) as TicketCategory[];
export const INVOICE_STATUSES = Object.keys(INVOICE_STATUS_LABELS) as InvoiceStatus[];
export const ROLES = Object.keys(ROLE_LABELS) as Role[];

