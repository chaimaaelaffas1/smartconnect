import { useState } from "react";
import type { FormEvent } from "react";

import { createPlan, updatePlan } from "../../api/billing";
import { Alert } from "../ui/Alert";
import { Button } from "../ui/Button";
import { Input } from "../ui/Input";
import { Modal } from "../ui/Modal";
import { Textarea } from "../ui/Textarea";
import { useToast } from "../../hooks/useToast";
import type { Plan } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import { validateLength } from "../../utils/validators";

interface PlanFormModalProps {
  /** null = création ; un forfait = modification */
  plan: Plan | null;
  onClose: () => void;
  onSaved: () => void;
}

interface FormErrors {
  name?: string;
  price?: string;
  data?: string;
  voice?: string;
  sms?: string;
}

/** "149,5" ou "149.50" -> 149.5 ; renvoie null si le format est invalide (2 décimales max). */
function parseDecimal(value: string): number | null {
  const normalized = value.trim().replace(",", ".");
  return /^\d+(\.\d{1,2})?$/.test(normalized) ? Number(normalized) : null;
}

function parseInteger(value: string): number | null {
  const normalized = value.trim();
  return /^\d+$/.test(normalized) ? Number(normalized) : null;
}

export function PlanFormModal({ plan, onClose, onSaved }: PlanFormModalProps) {
  const { notify } = useToast();
  const isEdit = plan !== null;

  const [name, setName] = useState(plan?.name ?? "");
  const [description, setDescription] = useState(plan?.description ?? "");
  const [price, setPrice] = useState(
    plan ? String(plan.monthly_price_mad) : "",
  );
  const [dataGb, setDataGb] = useState(plan ? String(plan.data_gb) : "");
  const [voice, setVoice] = useState(plan ? String(plan.voice_minutes) : "");
  const [sms, setSms] = useState(plan ? String(plan.sms_count) : "");
  const [isActive, setIsActive] = useState(plan?.is_active ?? true);
  const [errors, setErrors] = useState<FormErrors>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError(null);

    const priceValue = parseDecimal(price);
    const dataValue = parseDecimal(dataGb);
    const voiceValue = parseInteger(voice);
    const smsValue = parseInteger(sms);

    // Bornes identiques à celles du back-end
    const next: FormErrors = {
      name: validateLength(name, "Le nom", 2, 100) ?? undefined,
      price:
        priceValue === null || priceValue > 999_999
          ? "Prix invalide (nombre positif, 2 décimales max, 999 999 max)."
          : undefined,
      data:
        dataValue === null || dataValue > 9_999
          ? "Volume invalide (nombre positif, 2 décimales max, 9 999 max)."
          : undefined,
      voice:
        voiceValue === null || voiceValue > 1_000_000
          ? "Entier positif attendu (1 000 000 max)."
          : undefined,
      sms:
        smsValue === null || smsValue > 1_000_000
          ? "Entier positif attendu (1 000 000 max)."
          : undefined,
    };
    setErrors(next);
    if (Object.values(next).some((message) => message !== undefined)) return;

    // Les valeurs sont validées : on peut les utiliser (TypeScript demande de lever le doute "null")
    const payload = {
      name: name.trim(),
      description: description.trim() === "" ? null : description.trim(),
      monthly_price_mad: priceValue as number,
      data_gb: dataValue as number,
      voice_minutes: voiceValue as number,
      sms_count: smsValue as number,
    };

    setSubmitting(true);
    try {
      if (plan) {
        await updatePlan(plan.id, { ...payload, is_active: isActive });
        notify("success", "Forfait modifié.");
      } else {
        await createPlan(payload);
        notify("success", "Forfait créé.");
      }
      onSaved();
    } catch (error) {
      setSubmitError(getErrorMessage(error)); // ex. 409 « Un forfait porte déjà ce nom. »
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open
      title={isEdit ? "Modifier le forfait" : "Nouveau forfait"}
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Annuler
          </Button>
          <Button type="submit" form="plan-form" loading={submitting}>
            Enregistrer
          </Button>
        </>
      }
    >
      <form
        id="plan-form"
        onSubmit={handleSubmit}
        className="space-y-4"
        noValidate
      >
        {submitError && <Alert type="error">{submitError}</Alert>}

        <Input
          label="Nom du forfait"
          value={name}
          onChange={(event) => setName(event.target.value)}
          error={errors.name}
        />
        <Textarea
          label="Description (facultative)"
          rows={3}
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          maxLength={1000}
        />
        <div className="grid gap-4 sm:grid-cols-2">
          <Input
            label="Prix mensuel (MAD)"
            inputMode="decimal"
            value={price}
            onChange={(event) => setPrice(event.target.value)}
            error={errors.price}
          />
          <Input
            label="Data incluse (Go)"
            inputMode="decimal"
            value={dataGb}
            onChange={(event) => setDataGb(event.target.value)}
            error={errors.data}
          />
          <Input
            label="Minutes d'appels"
            inputMode="numeric"
            value={voice}
            onChange={(event) => setVoice(event.target.value)}
            error={errors.voice}
          />
          <Input
            label="SMS inclus"
            inputMode="numeric"
            value={sms}
            onChange={(event) => setSms(event.target.value)}
            error={errors.sms}
          />
        </div>
        {isEdit && (
          <label className="flex items-center gap-2 text-sm text-gray-700">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(event) => setIsActive(event.target.checked)}
              className="h-4 w-4 rounded border-gray-300 text-brand-600"
            />
            Forfait commercialisé (décocher pour le retirer de l'offre)
          </label>
        )}
      </form>
    </Modal>
  );
}
