import { useState } from "react";

import { listPlans, updatePlan } from "../../api/billing";
import { PlanFormModal } from "../../components/admin/PlanFormModal";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { PageHeader } from "../../components/ui/PageHeader";
import { useFetch } from "../../hooks/useFetch";
import { useToast } from "../../hooks/useToast";
import type { Plan } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import { formatMad, formatNumber } from "../../utils/format";

export function AdminPlansPage() {
  const { notify } = useToast();
  // true : l'admin voit AUSSI les forfaits retirés de l'offre
  const plans = useFetch(() => listPlans(true), []);

  const [creating, setCreating] = useState(false);
  const [editing, setEditing] = useState<Plan | null>(null);

  async function toggleActive(plan: Plan) {
    try {
      await updatePlan(plan.id, { is_active: !plan.is_active });
      notify(
        "success",
        plan.is_active
          ? "Forfait retiré de l'offre."
          : "Forfait de nouveau commercialisé.",
      );
      plans.reload();
    } catch (error) {
      notify("error", getErrorMessage(error));
    }
  }

  return (
    <div>
      <PageHeader
        title="Gestion des forfaits"
        subtitle="Offres fictives proposées aux clients."
        actions={
          <Button onClick={() => setCreating(true)}>Nouveau forfait</Button>
        }
      />

      <AsyncBoundary
        loading={plans.loading && plans.data === null}
        error={plans.error}
        onRetry={plans.reload}
      >
        {plans.data && plans.data.length > 0 ? (
          <Card>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200 text-sm">
                <thead className="bg-gray-50 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
                  <tr>
                    <th className="px-3 py-3">Nom</th>
                    <th className="px-3 py-3 text-right">Prix</th>
                    <th className="px-3 py-3 text-right">Data</th>
                    <th className="hidden px-3 py-3 text-right md:table-cell">
                      Appels
                    </th>
                    <th className="hidden px-3 py-3 text-right md:table-cell">
                      SMS
                    </th>
                    <th className="px-3 py-3">État</th>
                    <th className="px-3 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {plans.data.map((plan) => (
                    <tr key={plan.id} className="hover:bg-gray-50">
                      <td className="whitespace-nowrap px-3 py-3 font-medium text-gray-900">
                        {plan.name}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right">
                        {formatMad(plan.monthly_price_mad)}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right">
                        {formatNumber(
                          plan.data_gb,
                          plan.data_gb % 1 === 0 ? 0 : 1,
                        )}{" "}
                        Go
                      </td>
                      <td className="hidden whitespace-nowrap px-3 py-3 text-right md:table-cell">
                        {formatNumber(plan.voice_minutes)} min
                      </td>
                      <td className="hidden whitespace-nowrap px-3 py-3 text-right md:table-cell">
                        {formatNumber(plan.sms_count)}
                      </td>
                      <td className="px-3 py-3">
                        <Badge
                          className={
                            plan.is_active
                              ? "bg-green-100 text-green-800"
                              : "bg-gray-200 text-gray-700"
                          }
                        >
                          {plan.is_active ? "Commercialisé" : "Retiré"}
                        </Badge>
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex flex-wrap justify-end gap-2">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => setEditing(plan)}
                          >
                            Modifier
                          </Button>
                          <Button
                            size="sm"
                            variant={plan.is_active ? "danger" : "secondary"}
                            onClick={() => void toggleActive(plan)}
                          >
                            {plan.is_active ? "Retirer" : "Réactiver"}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        ) : (
          <EmptyState
            title="Aucun forfait"
            description="Créez un premier forfait."
          />
        )}
      </AsyncBoundary>

      {creating && (
        <PlanFormModal
          key="create"
          plan={null}
          onClose={() => setCreating(false)}
          onSaved={() => {
            setCreating(false);
            plans.reload();
          }}
        />
      )}
      {editing && (
        <PlanFormModal
          key={editing.id}
          plan={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            plans.reload();
          }}
        />
      )}
    </div>
  );
}
