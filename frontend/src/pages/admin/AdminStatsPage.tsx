import { useState } from "react";

import {
  getAgentsWorkload,
  getOverview,
  getTicketsByCategory,
  getTicketsByStatus,
  getTicketsPerDay,
} from "../../api/stats";
import { AgentWorkloadChart } from "../../components/charts/AgentWorkloadChart";
import { CategoryPieChart } from "../../components/charts/CategoryPieChart";
import { ChartCard } from "../../components/charts/ChartCard";
import { StatusBarChart } from "../../components/charts/StatusBarChart";
import { TicketsPerDayChart } from "../../components/charts/TicketsPerDayChart";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Card } from "../../components/ui/Card";
import { PageHeader } from "../../components/ui/PageHeader";
import { Select } from "../../components/ui/Select";
import { StatCard } from "../../components/ui/StatCard";
import { useFetch } from "../../hooks/useFetch";
import { formatNumber, formatPercent } from "../../utils/format";

const DAYS_OPTIONS = [7, 14, 30, 60, 90].map((days) => ({
  value: String(days),
  label: `${days} derniers jours`,
}));

export function AdminStatsPage() {
  const [days, setDays] = useState(30);

  const overview = useFetch(() => getOverview(), []);
  const perDay = useFetch(() => getTicketsPerDay(days), [days]); // recharge quand "days" change
  const byStatus = useFetch(() => getTicketsByStatus(), []);
  const byCategory = useFetch(() => getTicketsByCategory(), []);
  const workload = useFetch(() => getAgentsWorkload(), []);

  const stats = overview.data;

  return (
    <div>
      <PageHeader
        title="Statistiques"
        subtitle="Analyse détaillée de l'activité du support."
      />

      <AsyncBoundary
        loading={overview.loading && stats === null}
        error={overview.error}
        onRetry={overview.reload}
      >
        {stats && (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard label="Tickets au total" value={stats.total_tickets} />
              <StatCard
                label="Tickets actifs"
                value={stats.active_tickets}
                hint={`${stats.unassigned_active_tickets} non assigné(s)`}
              />
              <StatCard
                label="Temps moyen de résolution"
                value={
                  stats.avg_resolution_hours !== null
                    ? `${formatNumber(stats.avg_resolution_hours, 1)} h`
                    : "—"
                }
              />
              <StatCard
                label="Précision estimée de l'IA"
                value={
                  stats.ai_accuracy_rate !== null
                    ? formatPercent(stats.ai_accuracy_rate)
                    : "—"
                }
                hint={`${stats.ai_corrected_tickets} catégorie(s) corrigée(s)`}
              />
            </div>

            <Card className="mt-4">
              <p className="text-xs text-gray-500">
                <strong>À lire avec prudence :</strong> la précision estimée
                vaut 1 − (catégories corrigées ÷ tickets). Une erreur de l'IA
                que personne n'a corrigée n'est pas détectée : ce taux est donc{" "}
                <strong>optimiste</strong>. En phase 06, l'évaluation du modèle
                (précision, rappel, F1) se fait sur un jeu de test indépendant.
              </p>
            </Card>
          </>
        )}
      </AsyncBoundary>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <div className="lg:col-span-2">
          <Card
            title="Tickets créés par jour"
            action={
              <div className="w-48">
                <Select
                  label="Période"
                  value={String(days)}
                  onChange={(event) => setDays(Number(event.target.value))}
                  options={DAYS_OPTIONS}
                />
              </div>
            }
          >
            <AsyncBoundary
              loading={perDay.loading && perDay.data === null}
              error={perDay.error}
              onRetry={perDay.reload}
            >
              {perDay.data && <TicketsPerDayChart data={perDay.data} />}
            </AsyncBoundary>
          </Card>
        </div>

        <ChartCard title="Tickets par statut">
          <AsyncBoundary
            loading={byStatus.loading && byStatus.data === null}
            error={byStatus.error}
            onRetry={byStatus.reload}
          >
            {byStatus.data && <StatusBarChart data={byStatus.data} />}
          </AsyncBoundary>
        </ChartCard>

        <ChartCard title="Tickets par catégorie">
          <AsyncBoundary
            loading={byCategory.loading && byCategory.data === null}
            error={byCategory.error}
            onRetry={byCategory.reload}
          >
            {byCategory.data && <CategoryPieChart data={byCategory.data} />}
          </AsyncBoundary>
        </ChartCard>

        <div className="lg:col-span-2">
          <ChartCard title="Charge de travail par agent">
            <AsyncBoundary
              loading={workload.loading && workload.data === null}
              error={workload.error}
              onRetry={workload.reload}
            >
              {workload.data && <AgentWorkloadChart data={workload.data} />}
            </AsyncBoundary>
          </ChartCard>
        </div>
      </div>
    </div>
  );
}
