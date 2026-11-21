import { Card } from "../components/ui/Card";
import { PageHeader } from "../components/ui/PageHeader";
import { useAuth } from "../hooks/useAuth";
import { ClientDashboard } from "./dashboard/ClientDashboard";

export function DashboardPage() {
  const { user } = useAuth();
  if (!user) return null;

  if (user.role === "client") return <ClientDashboard />;

  // Les dashboards agent et admin sont construits en partie D
  return (
    <div>
      <PageHeader title={`Bonjour ${user.full_name}`} />
      <Card title="Tableau de bord">
        <p className="text-sm text-gray-600">
          Ce tableau de bord arrive dans la partie D.
        </p>
      </Card>
    </div>
  );
}
