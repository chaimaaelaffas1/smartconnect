import { Card } from "../components/ui/Card";
import { PageHeader } from "../components/ui/PageHeader";
import { useAuth } from "../hooks/useAuth";
import { ROLE_LABELS } from "../utils/labels";

export function DashboardPage() {
  const { user } = useAuth();
  if (!user) return null;

  return (
    <div>
      <PageHeader
        title={`Bonjour ${user.full_name}`}
        subtitle={`Connecté en tant que ${ROLE_LABELS[user.role]}`}
      />
      <Card title="Tableau de bord">
        <p className="text-sm text-gray-600">
          Les tableaux de bord arrivent dans les prochaines étapes.
        </p>
      </Card>
    </div>
  );
}
