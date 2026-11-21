import { useState } from "react";
import type { FormEvent } from "react";

import { createTicket } from "../../api/tickets";
import {
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
} from "../../components/tickets/TicketBadges";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { Input } from "../../components/ui/Input";
import { LinkButton } from "../../components/ui/LinkButton";
import { PageHeader } from "../../components/ui/PageHeader";
import { Textarea } from "../../components/ui/Textarea";
import { useToast } from "../../hooks/useToast";
import type { Ticket } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import { formatPercent } from "../../utils/format";
import { validateLength } from "../../utils/validators";

const SUBJECT_MAX = 150;
const DESCRIPTION_MAX = 3000;

export function TicketNewPage() {
  const { notify } = useToast();

  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [errors, setErrors] = useState<{
    subject?: string;
    description?: string;
  }>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [created, setCreated] = useState<Ticket | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError(null);

    // Mêmes bornes que le back-end : sujet 5-150, description 20-3000
    const next = {
      subject: validateLength(subject, "Le sujet", 5, SUBJECT_MAX) ?? undefined,
      description:
        validateLength(description, "La description", 20, DESCRIPTION_MAX) ??
        undefined,
    };
    setErrors(next);
    if (next.subject || next.description) return;

    setSubmitting(true);
    try {
      const ticket = await createTicket({
        subject: subject.trim(),
        description: description.trim(),
      });
      setCreated(ticket);
      notify("success", `Réclamation ${ticket.reference} enregistrée.`);
    } catch (error) {
      setSubmitError(getErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  }

  function startNew() {
    setSubject("");
    setDescription("");
    setErrors({});
    setCreated(null);
  }

  // --- Écran de confirmation---
  if (created) {
    return (
      <div>
        <PageHeader title="Réclamation enregistrée" />
        <Card className="max-w-2xl">
          <Alert type="success">
            Votre réclamation <strong>{created.reference}</strong> a bien été
            enregistrée.
          </Alert>

          <dl className="mt-5 space-y-3 text-sm">
            <div className="flex items-center justify-between gap-4">
              <dt className="text-gray-500">
                Catégorie suggérée automatiquement
              </dt>
              <dd className="flex items-center gap-2">
                <CategoryBadge category={created.category} />
                {created.ai_confidence !== null && (
                  <span className="text-xs text-gray-500">
                    confiance {formatPercent(created.ai_confidence)}
                  </span>
                )}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-4">
              <dt className="text-gray-500">Priorité</dt>
              <dd>
                <PriorityBadge priority={created.priority} />
              </dd>
            </div>
            <div className="flex items-center justify-between gap-4">
              <dt className="text-gray-500">Statut</dt>
              <dd>
                <StatusBadge status={created.status} />
              </dd>
            </div>
          </dl>

          <p className="mt-4 text-xs text-gray-500">
            La catégorie est proposée par un système automatique ; un agent
            pourra la corriger si nécessaire.
          </p>

          <div className="mt-6 flex flex-wrap gap-2">
            <LinkButton to={`/app/tickets/${created.id}`}>
              Voir le ticket
            </LinkButton>
            <Button variant="secondary" onClick={startNew}>
              Nouvelle réclamation
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title="Nouvelle réclamation"
        subtitle="Décrivez votre problème : nous le classons automatiquement."
      />
      <Card className="max-w-2xl">
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {submitError && <Alert type="error">{submitError}</Alert>}

          <Input
            label="Sujet"
            value={subject}
            onChange={(event) => setSubject(event.target.value)}
            maxLength={SUBJECT_MAX}
            error={errors.subject}
            hint="5 à 150 caractères."
          />
          <Textarea
            label="Description"
            rows={7}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            maxLength={DESCRIPTION_MAX}
            error={errors.description}
            hint={`20 à 3000 caractères — ${description.trim().length} saisis.`}
          />

          <div className="flex flex-wrap gap-2">
            <Button type="submit" loading={submitting}>
              Envoyer la réclamation
            </Button>
            <LinkButton to="/app/tickets" variant="secondary">
              Annuler
            </LinkButton>
          </div>
        </form>
      </Card>
    </div>
  );
}
