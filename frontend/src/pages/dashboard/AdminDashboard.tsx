import { Link } from "react-router-dom";

import {
  getOverview,
  getTicketsByCategory,
  getTicketsPerDay,
} from "../../api/stats";
import { CategoryPieChart } from "../../components/charts/CategoryPieChart";
import { ChartCard } from "../../components/charts/ChartCard";
import { TicketsPerDayChart } from "../../components/charts/TicketsPerDayChart";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { LinkButton } from "../../components/ui/LinkButton";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard } from "../../components/ui/StatCard";
import { useFetch } from "../../hooks/useFetch";
import { formatNumber } from "../../utils/format";

export function AdminDashboard() {
  const overview = useFetch(() => getOverview(), []);
  const perDay = useFetch(() => getTicketsPerDay(30), []);
  const byCategory = useFetch(() => getTicketsByCategory(), []);

  const stats = overview.data;

  return (
    <div>
      <PageHeader
        title="Tableau de bord administrateur"
        subtitle="Vue d'ensemble de l'activité du support."
        actions={
          <LinkButton to="/app/admin/stats">Statistiques détaillées</LinkButton>
        }
      />

      <AsyncBoundary
        loading={overview.loading && stats === null}
        error={overview.error}
        onRetry={overview.reload}
      >
        {stats && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Tickets au total"
              value={stats.total_tickets}
              hint={`${stats.total_clients} clients`}
            />
            <StatCard
              label="Tickets actifs"
              value={stats.active_tickets}
              hint={`${stats.unassigned_active_tickets} non assigné(s)`}
            />
            <StatCard label="Résolus ou clôturés" value={stats.done_tickets} />
            <StatCard
              label="Temps moyen de résolution"
              value={
                stats.avg_resolution_hours !== null
                  ? `${formatNumber(stats.avg_resolution_hours, 1)} h`
                  : "—"
              }
            />
          </div>
        )}
      </AsyncBoundary>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <ChartCard title="Tickets créés (30 derniers jours)">
          <AsyncBoundary
            loading={perDay.loading && perDay.data === null}
            error={perDay.error}
            onRetry={perDay.reload}
          >
            {perDay.data && <TicketsPerDayChart data={perDay.data} />}
          </AsyncBoundary>
        </ChartCard>

        <ChartCard title="Répartition par catégorie">
          <AsyncBoundary
            loading={byCategory.loading && byCategory.data === null}
            error={byCategory.error}
            onRetry={byCategory.reload}
          >
            {byCategory.data && <CategoryPieChart data={byCategory.data} />}
          </AsyncBoundary>
        </ChartCard>
      </div>

      <p className="mt-6 text-sm text-gray-500">
        Besoin de gérer les comptes ou les forfaits ?{" "}
        <Link
          to="/app/admin/users"
          className="font-medium text-brand-600 hover:underline"
        >
          Utilisateurs
        </Link>{" "}
        ·{" "}
        <Link
          to="/app/admin/plans"
          className="font-medium text-brand-600 hover:underline"
        >
          Forfaits
        </Link>
      </p>
    </div>
  );
}
