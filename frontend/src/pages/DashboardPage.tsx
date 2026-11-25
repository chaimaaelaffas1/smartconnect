import { lazy } from "react";

import { useAuth } from "../hooks/useAuth";
import { AgentDashboard } from "./dashboard/AgentDashboard";
import { ClientDashboard } from "./dashboard/ClientDashboard";

// Chargé à la demande : embarque la bibliothèque de graphiques (Suspense est dans AppLayout)
const AdminDashboard = lazy(() =>
  import("./dashboard/AdminDashboard").then((module) => ({
    default: module.AdminDashboard,
  })),
);

/** Aiguille vers le bon tableau de bord selon le rôle (FR-DSH-01 à FR-DSH-03). */
export function DashboardPage() {
  const { user } = useAuth();
  if (!user) return null;

  switch (user.role) {
    case "admin":
      return <AdminDashboard />;
    case "agent":
      return <AgentDashboard />;
    default:
      return <ClientDashboard />;
  }
}
