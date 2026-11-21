import { getMySubscriptions, listPlans } from "../../api/billing";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Alert } from "../../components/ui/Alert";
import { Badge } from "../../components/ui/Badge";
import { LinkButton } from "../../components/ui/LinkButton";
import { PageHeader } from "../../components/ui/PageHeader";
import { useFetch } from "../../hooks/useFetch";
import { formatMad, formatNumber } from "../../utils/format";

export function PlansPage() {
  const plans = useFetch(() => listPlans(), []);
  const subscriptions = useFetch(() => getMySubscriptions(), []);

  // Ensemble des identifiants de forfaits que le client utilise actuellement
  const currentPlanIds = new Set(
    (subscriptions.data ?? [])
      .filter((subscription) => subscription.status !== "terminated")
      .map((subscription) => subscription.plan.id),
  );

  return (
    <div>
      <PageHeader
        title="Forfaits"
        subtitle="Les offres disponibles (noms et tarifs fictifs)."
      />

      <Alert type="info" className="mb-6">
        Pour changer de forfait, déposez une réclamation en choisissant le sujet
        « Changement de forfait ».
        <LinkButton to="/app/tickets/new" variant="secondary" className="ml-3">
          Nouvelle réclamation
        </LinkButton>
      </Alert>

      <AsyncBoundary
        loading={plans.loading && plans.data === null}
        error={plans.error}
        onRetry={plans.reload}
      >
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {(plans.data ?? []).map((plan) => {
            const isCurrent = currentPlanIds.has(plan.id);
            return (
              <article
                key={plan.id}
                className={`flex flex-col rounded-xl border bg-white p-5 shadow-sm ${
                  isCurrent
                    ? "border-brand-500 ring-2 ring-brand-200"
                    : "border-gray-200"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <h2 className="text-lg font-semibold text-gray-900">
                    {plan.name}
                  </h2>
                  {isCurrent && (
                    <Badge className="bg-brand-100 text-brand-800">
                      Votre forfait
                    </Badge>
                  )}
                </div>
                <p className="mt-1 flex-1 text-sm text-gray-500">
                  {plan.description}
                </p>
                <p className="mt-4 text-3xl font-bold text-brand-600">
                  {formatMad(plan.monthly_price_mad)}
                  <span className="text-sm font-normal text-gray-500">
                    {" "}
                    / mois
                  </span>
                </p>
                <ul className="mt-4 space-y-1 text-sm text-gray-700">
                  <li>
                    📶{" "}
                    {formatNumber(plan.data_gb, plan.data_gb % 1 === 0 ? 0 : 1)}{" "}
                    Go de data
                  </li>
                  <li>
                    📞 {formatNumber(plan.voice_minutes)} minutes d'appels
                  </li>
                  <li>✉️ {formatNumber(plan.sms_count)} SMS</li>
                </ul>
              </article>
            );
          })}
        </div>
      </AsyncBoundary>
    </div>
  );
}
