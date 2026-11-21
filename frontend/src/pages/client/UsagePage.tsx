import { useState } from "react";

import { getMyUsage, getMyUsageHistory } from "../../api/billing";
import { UsageHistoryChart } from "../../components/charts/UsageHistoryChart";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { SimulatedBadge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { PageHeader } from "../../components/ui/PageHeader";
import { Select } from "../../components/ui/Select";
import { UsageLineCard } from "../../components/usage/UsageLineCard";
import { useFetch } from "../../hooks/useFetch";
import { formatMonthShort } from "../../utils/format";

type Metric = "data" | "voice" | "sms";

const METRICS: Record<Metric, { label: string; unit: string }> = {
  data: { label: "Data", unit: "Go" },
  voice: { label: "Appels", unit: "min" },
  sms: { label: "SMS", unit: "SMS" },
};

const METRIC_OPTIONS = (Object.keys(METRICS) as Metric[]).map((key) => ({
  value: key,
  label: METRICS[key].label,
}));

export function UsagePage() {
  const usage = useFetch(() => getMyUsage(), []);
  const history = useFetch(() => getMyUsageHistory(6), []);

  const [selectedLineId, setSelectedLineId] = useState<number | null>(null);
  const [metric, setMetric] = useState<Metric>("data");

  const lines = usage.data ?? [];
  // Par défaut : la première ligne du client
  const activeLineId = selectedLineId ?? lines[0]?.subscription_id ?? null;
  const activeLine = lines.find(
    (line) => line.subscription_id === activeLineId,
  );

  // Données du graphique : historique de la ligne choisie, pour la mesure choisie
  const rows = (history.data ?? [])
    .filter((item) => item.subscription_id === activeLineId)
    .map((item) => ({
      month: formatMonthShort(item.period_month),
      value:
        metric === "data"
          ? item.data_used_gb
          : metric === "voice"
            ? item.voice_used_minutes
            : item.sms_used,
    }));

  const included = !activeLine
    ? 0
    : metric === "data"
      ? activeLine.data_included_gb
      : metric === "voice"
        ? activeLine.voice_included_minutes
        : activeLine.sms_included;

  return (
    <div>
      <PageHeader
        title="Consommation"
        subtitle="Votre consommation du mois et son historique."
        actions={<SimulatedBadge />}
      />

      <AsyncBoundary
        loading={usage.loading && usage.data === null}
        error={usage.error}
        onRetry={usage.reload}
      >
        {lines.length === 0 ? (
          <EmptyState
            title="Aucun abonnement"
            description="Aucune ligne n'est associée à votre compte."
          />
        ) : (
          <div className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2">
              {lines.map((line) => (
                <UsageLineCard key={line.subscription_id} usage={line} />
              ))}
            </div>

            <Card title="Historique sur 6 mois">
              <div className="mb-4 grid gap-4 sm:grid-cols-2">
                {lines.length > 1 && (
                  <Select
                    label="Ligne"
                    value={String(activeLineId ?? "")}
                    onChange={(event) =>
                      setSelectedLineId(Number(event.target.value))
                    }
                    options={lines.map((line) => ({
                      value: String(line.subscription_id),
                      label: `${line.phone_number} — ${line.plan_name}`,
                    }))}
                  />
                )}
                <Select
                  label="Mesure"
                  value={metric}
                  onChange={(event) => setMetric(event.target.value as Metric)}
                  options={METRIC_OPTIONS}
                />
              </div>

              <AsyncBoundary
                loading={history.loading && history.data === null}
                error={history.error}
                onRetry={history.reload}
              >
                {rows.length > 0 ? (
                  <UsageHistoryChart
                    rows={rows}
                    included={included}
                    unit={METRICS[metric].unit}
                    label={METRICS[metric].label}
                  />
                ) : (
                  <EmptyState title="Pas d'historique disponible" />
                )}
              </AsyncBoundary>
            </Card>
          </div>
        )}
      </AsyncBoundary>
    </div>
  );
}
