import { useState } from "react";
import type { FormEvent } from "react";

import {
  createSubscription,
  listPlans,
  listSubscriptions,
  updateSubscription,
} from "../../api/billing";
import { Alert } from "../ui/Alert";
import { AsyncBoundary } from "../ui/AsyncBoundary";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Input } from "../ui/Input";
import { Modal } from "../ui/Modal";
import { Select } from "../ui/Select";
import { useFetch } from "../../hooks/useFetch";
import { useToast } from "../../hooks/useToast";
import type { SubscriptionStatus, User } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import { formatDate, formatMad } from "../../utils/format";
import { SUBSCRIPTION_STATUS_LABELS } from "../../utils/labels";

interface UserSubscriptionsModalProps {
  user: User;
  onClose: () => void;
}

const STATUS_STYLES: Record<SubscriptionStatus, string> = {
  active: "bg-green-100 text-green-800",
  suspended: "bg-amber-100 text-amber-800",
  terminated: "bg-gray-200 text-gray-700",
};

export function UserSubscriptionsModal({
  user,
  onClose,
}: UserSubscriptionsModalProps) {
  const { notify } = useToast();
  const subscriptions = useFetch(() => listSubscriptions(user.id), [user.id]);
  const plans = useFetch(() => listPlans(), []);

  const [planId, setPlanId] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    if (planId === "") return setFormError("Choisissez un forfait.");
    if (!/^\+?[0-9 ]{8,20}$/.test(phoneNumber.trim())) {
      return setFormError(
        "Le numéro doit contenir 8 à 20 chiffres (ex. 0612345678).",
      );
    }

    setBusy(true);
    try {
      await createSubscription({
        user_id: user.id,
        plan_id: Number(planId),
        phone_number: phoneNumber.trim(),
      });
      notify("success", "Abonnement ajouté.");
      setPhoneNumber("");
      setPlanId("");
      subscriptions.reload();
    } catch (error) {
      setFormError(getErrorMessage(error)); // ex. 409 « Ce numéro est déjà associé… »
    } finally {
      setBusy(false);
    }
  }

  async function changeStatus(
    subscriptionId: number,
    status: SubscriptionStatus,
  ) {
    setBusy(true);
    try {
      await updateSubscription(subscriptionId, { status });
      notify(
        "success",
        `Abonnement : ${SUBSCRIPTION_STATUS_LABELS[status].toLowerCase()}.`,
      );
      subscriptions.reload();
    } catch (error) {
      notify("error", getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      open
      title={`Abonnements de ${user.full_name}`}
      onClose={onClose}
      footer={
        <Button variant="secondary" onClick={onClose}>
          Fermer
        </Button>
      }
    >
      <AsyncBoundary
        loading={subscriptions.loading && subscriptions.data === null}
        error={subscriptions.error}
        onRetry={subscriptions.reload}
      >
        {subscriptions.data && subscriptions.data.length > 0 ? (
          <ul className="divide-y divide-gray-100">
            {subscriptions.data.map((subscription) => (
              <li key={subscription.id} className="py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-semibold text-gray-900">
                      {subscription.phone_number}
                    </p>
                    <p className="text-xs text-gray-500">
                      {subscription.plan.name} ·{" "}
                      {formatMad(subscription.plan.monthly_price_mad)}/mois ·
                      depuis le {formatDate(subscription.start_date)}
                    </p>
                  </div>
                  <Badge className={STATUS_STYLES[subscription.status]}>
                    {SUBSCRIPTION_STATUS_LABELS[subscription.status]}
                  </Badge>
                </div>
                {subscription.status !== "terminated" && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {subscription.status === "active" ? (
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={busy}
                        onClick={() =>
                          changeStatus(subscription.id, "suspended")
                        }
                      >
                        Suspendre
                      </Button>
                    ) : (
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={busy}
                        onClick={() => changeStatus(subscription.id, "active")}
                      >
                        Réactiver
                      </Button>
                    )}
                    <Button
                      size="sm"
                      variant="danger"
                      disabled={busy}
                      onClick={() => {
                        if (
                          window.confirm(
                            "Résilier cet abonnement ? Cette action est définitive.",
                          )
                        ) {
                          void changeStatus(subscription.id, "terminated");
                        }
                      }}
                    >
                      Résilier
                    </Button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-gray-500">
            Aucun abonnement pour ce client.
          </p>
        )}
      </AsyncBoundary>

      <form
        onSubmit={handleAdd}
        className="mt-6 space-y-3 border-t border-gray-200 pt-4"
        noValidate
      >
        <h3 className="text-sm font-semibold text-gray-900">
          Ajouter un abonnement
        </h3>
        {formError && <Alert type="error">{formError}</Alert>}
        <Select
          label="Forfait"
          value={planId}
          onChange={(event) => setPlanId(event.target.value)}
          options={[
            { value: "", label: "Choisir un forfait…" },
            ...(plans.data ?? []).map((plan) => ({
              value: String(plan.id),
              label: `${plan.name} — ${formatMad(plan.monthly_price_mad)}`,
            })),
          ]}
        />
        <Input
          label="Numéro de ligne (fictif)"
          type="tel"
          value={phoneNumber}
          onChange={(event) => setPhoneNumber(event.target.value)}
          placeholder="0612345678"
        />
        <Button type="submit" loading={busy}>
          Ajouter
        </Button>
      </form>
    </Modal>
  );
}
