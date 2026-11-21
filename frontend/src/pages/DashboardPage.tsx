import { useAuth } from "../hooks/useAuth";
import { AdminDashboard } from "./dashboard/AdminDashboard";
import { AgentDashboard } from "./dashboard/AgentDashboard";
import { ClientDashboard } from "./dashboard/ClientDashboard";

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
