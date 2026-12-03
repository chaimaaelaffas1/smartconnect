import { useState } from "react";
import type { FormEvent } from "react";
import { Link, useParams } from "react-router-dom";

import {
  addMessage,
  assignTicket,
  changeStatus,
  getHistory,
  getTicket,
  listMessages,
  updateCategory,
} from "../../api/tickets";
import { listUsers } from "../../api/users";
import {
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
} from "../../components/tickets/TicketBadges";
import { Alert } from "../../components/ui/Alert";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { Select } from "../../components/ui/Select";
import { Textarea } from "../../components/ui/Textarea";
import { useAuth } from "../../hooks/useAuth";
import { useFetch } from "../../hooks/useFetch";
import { useToast } from "../../hooks/useToast";
import type { TicketCategory, TicketStatus, User } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import { needsReview } from "../../utils/ai";
import { formatDateTime, formatPercent } from "../../utils/format";
import {
  CATEGORY_LABELS,
  ROLE_LABELS,
  STATUS_LABELS,
  TICKET_CATEGORIES,
} from "../../utils/labels";
import { getStatusActions, isStaffRole } from "../../utils/ticketRules";

const CATEGORY_OPTIONS = TICKET_CATEGORIES.map((value) => ({
  value,
  label: CATEGORY_LABELS[value],
}));

export function TicketDetailPage() {
  const { id } = useParams(); // lit ":id" dans l'URL /app/tickets/:id
  const ticketId = Number(id);
  const { user } = useAuth();
  const { notify } = useToast();

  const ticketQuery = useFetch(() => getTicket(ticketId), [ticketId]);
  const messagesQuery = useFetch(() => listMessages(ticketId), [ticketId]);
  const historyQuery = useFetch(() => getHistory(ticketId), [ticketId]);

  // Liste des agents : utile (et autorisée par l'API) seulement pour un administrateur
  const isAdmin = user?.role === "admin";
  const agentsQuery = useFetch(
    () =>
      isAdmin
        ? listUsers({ role: "agent", page: 1, page_size: 100 }).then(
            (page) => page.items,
          )
        : Promise.resolve<User[]>([]),
    [isAdmin],
  );

  const [content, setContent] = useState("");
  const [internal, setInternal] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState("");
  const [busy, setBusy] = useState(false);

  if (!user) return null;
  if (Number.isNaN(ticketId))
    return <Alert type="error">Identifiant de ticket invalide.</Alert>;

  const ticket = ticketQuery.data;
  const staff = isStaffRole(user.role);

  function reloadAll() {
    ticketQuery.reload();
    messagesQuery.reload();
    historyQuery.reload();
  }

  /** Exécute une action API avec gestion uniforme : occupé -> succès/erreur (toast) -> rechargement. */
  async function run(action: () => Promise<unknown>, successMessage: string) {
    setBusy(true);
    try {
      await action();
      notify("success", successMessage);
      reloadAll();
    } catch (error) {
      notify("error", getErrorMessage(error)); // ex. 403 « Ce ticket est assigné à un autre agent. »
    } finally {
      setBusy(false);
    }
  }

  async function handleSendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = content.trim();
    if (text === "") {
      notify("error", "Le message est vide.");
      return;
    }
    await run(
      async () => {
        await addMessage(ticketId, text, internal);
        setContent("");
        setInternal(false);
      },
      internal ? "Note interne ajoutée." : "Message envoyé.",
    );
  }

  const closed = ticket?.status === "closed";
  const statusActions = ticket
    ? getStatusActions(ticket.status, user.role)
    : [];

  return (
    <div>
      <Link
        to="/app/tickets"
        className="mb-4 inline-block text-sm font-medium text-brand-600 hover:underline"
      >
        ← Retour aux tickets
      </Link>

      <AsyncBoundary
        loading={ticketQuery.loading && ticket === null}
        error={ticketQuery.error}
        errorStatus={ticketQuery.errorStatus}
        onRetry={ticketQuery.reload}
      >
        {ticket && (
          <>
            {/* En-tête */}
            <div className="mb-6">
              <p className="font-mono text-xs text-gray-500">
                {ticket.reference}
              </p>
              <h1 className="mt-1 text-2xl font-bold text-gray-900">
                {ticket.subject}
              </h1>
              <div className="mt-3 flex flex-wrap gap-2">
                <StatusBadge status={ticket.status} />
                <PriorityBadge priority={ticket.priority} />
                <CategoryBadge category={ticket.category} />
                {staff &&
                  needsReview(ticket.category_source, ticket.ai_confidence) && (
                    <Badge className="bg-amber-100 text-amber-800">
                      Catégorie à vérifier
                    </Badge>
                  )}
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-3">
              {/* ---------- Colonne gauche : description + conversation ---------- */}
              <div className="space-y-6 lg:col-span-2">
                <Card title="Description">
                  {/* whitespace-pre-wrap conserve les retours à la ligne ; React échappe le texte (pas de XSS) */}
                  <p className="whitespace-pre-wrap break-words text-sm text-gray-700">
                    {ticket.description}
                  </p>
                </Card>

                <Card title="Conversation">
                  <AsyncBoundary
                    loading={
                      messagesQuery.loading && messagesQuery.data === null
                    }
                    error={messagesQuery.error}
                    onRetry={messagesQuery.reload}
                  >
                    {messagesQuery.data && messagesQuery.data.length > 0 ? (
                      <ul className="space-y-3">
                        {messagesQuery.data.map((message) => {
                          const mine = message.author_id === user.id;
                          const style = message.is_internal
                            ? "border-amber-300 bg-amber-50"
                            : mine
                              ? "border-brand-200 bg-brand-50"
                              : "border-gray-200 bg-gray-50";
                          return (
                            <li
                              key={message.id}
                              className={`rounded-lg border p-3 ${style}`}
                            >
                              <div className="mb-1 flex flex-wrap items-center justify-between gap-2 text-xs text-gray-500">
                                <span className="font-medium text-gray-700">
                                  {message.author_name} ·{" "}
                                  {ROLE_LABELS[message.author_role]}
                                </span>
                                <span className="flex items-center gap-2">
                                  {message.is_internal && (
                                    <Badge className="bg-amber-200 text-amber-900">
                                      Note interne
                                    </Badge>
                                  )}
                                  {formatDateTime(message.created_at)}
                                </span>
                              </div>
                              <p className="whitespace-pre-wrap break-words text-sm text-gray-800">
                                {message.content}
                              </p>
                            </li>
                          );
                        })}
                      </ul>
                    ) : (
                      <p className="text-sm text-gray-500">
                        Aucun message pour le moment.
                      </p>
                    )}
                  </AsyncBoundary>

                  {closed ? (
                    <Alert type="info" className="mt-4">
                      Ce ticket est clôturé : il n'est plus possible d'ajouter
                      des messages.
                    </Alert>
                  ) : (
                    <form
                      onSubmit={handleSendMessage}
                      className="mt-5 space-y-3"
                      noValidate
                    >
                      <Textarea
                        label={
                          internal
                            ? "Note interne (invisible pour le client)"
                            : "Votre message"
                        }
                        rows={4}
                        value={content}
                        onChange={(event) => setContent(event.target.value)}
                        maxLength={3000}
                      />
                      {staff && (
                        <label className="flex items-center gap-2 text-sm text-gray-700">
                          <input
                            type="checkbox"
                            checked={internal}
                            onChange={(event) =>
                              setInternal(event.target.checked)
                            }
                            className="h-4 w-4 rounded border-gray-300 text-brand-600"
                          />
                          Note interne (visible uniquement par les agents et
                          administrateurs)
                        </label>
                      )}
                      <Button type="submit" loading={busy}>
                        {internal ? "Ajouter la note" : "Envoyer"}
                      </Button>
                    </form>
                  )}
                </Card>
              </div>

              {/* ---------- Colonne droite : informations, actions, historique ---------- */}
              <div className="space-y-6">
                <Card title="Informations">
                  <dl className="space-y-3 text-sm">
                    <InfoRow label="Client" value={ticket.customer_name} />
                    <InfoRow
                      label="Agent"
                      value={ticket.assigned_agent_name ?? "Non assigné"}
                    />
                    <InfoRow
                      label="Catégorie"
                      value={
                        ticket.category_source === "manual"
                          ? "Corrigée par un agent"
                          : ticket.ai_confidence !== null
                            ? `Suggérée automatiquement (confiance ${formatPercent(ticket.ai_confidence)})${
                                needsReview(
                                  ticket.category_source,
                                  ticket.ai_confidence,
                                )
                                  ? " — à vérifier"
                                  : ""
                              }`
                            : "Suggérée automatiquement"
                      }
                    />

                    <InfoRow
                      label="Créé le"
                      value={formatDateTime(ticket.created_at)}
                    />
                    <InfoRow
                      label="Mis à jour"
                      value={formatDateTime(ticket.updated_at)}
                    />
                    {ticket.resolved_at && (
                      <InfoRow
                        label="Résolu le"
                        value={formatDateTime(ticket.resolved_at)}
                      />
                    )}
                  </dl>
                </Card>

                {(statusActions.length > 0 || (staff && !closed)) && (
                  <Card title="Actions">
                    <div className="space-y-4">
                      {statusActions.length > 0 && (
                        <div className="flex flex-wrap gap-2">
                          {statusActions.map((action) => (
                            <Button
                              key={action.to}
                              variant={action.variant}
                              size="sm"
                              disabled={busy}
                              onClick={() =>
                                run(
                                  () => changeStatus(ticketId, action.to),
                                  `Statut mis à jour : ${STATUS_LABELS[action.to as TicketStatus]}.`,
                                )
                              }
                            >
                              {action.label}
                            </Button>
                          ))}
                        </div>
                      )}

                      {/* Agent : se l'assigner si le ticket est libre */}
                      {user.role === "agent" &&
                        !closed &&
                        ticket.assigned_agent_id === null && (
                          <Button
                            variant="secondary"
                            size="sm"
                            disabled={busy}
                            onClick={() =>
                              run(
                                () => assignTicket(ticketId, user.id),
                                "Ticket assigné à vous.",
                              )
                            }
                          >
                            M'assigner ce ticket
                          </Button>
                        )}

                      {/* Admin : assigner à un agent quelconque */}
                      {isAdmin && !closed && (
                        <div className="space-y-2">
                          <Select
                            label="Assigner à un agent"
                            value={selectedAgent}
                            onChange={(event) =>
                              setSelectedAgent(event.target.value)
                            }
                            options={[
                              { value: "", label: "Choisir un agent…" },
                              ...(agentsQuery.data ?? []).map((agent) => ({
                                value: String(agent.id),
                                label: agent.full_name,
                              })),
                            ]}
                          />
                          <div className="flex flex-wrap gap-2">
                            <Button
                              size="sm"
                              disabled={busy || selectedAgent === ""}
                              onClick={() =>
                                run(
                                  () =>
                                    assignTicket(
                                      ticketId,
                                      Number(selectedAgent),
                                    ),
                                  "Ticket assigné.",
                                )
                              }
                            >
                              Assigner
                            </Button>
                            {ticket.assigned_agent_id !== null && (
                              <Button
                                variant="ghost"
                                size="sm"
                                disabled={busy}
                                onClick={() =>
                                  run(
                                    () => assignTicket(ticketId, null),
                                    "Assignation retirée.",
                                  )
                                }
                              >
                                Retirer l'assignation
                              </Button>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Personnel : corriger la catégorie proposée par l'IA */}
                      {staff && !closed && (
                        <Select
                          label="Corriger la catégorie"
                          value={ticket.category}
                          disabled={busy}
                          onChange={(event) =>
                            run(
                              () =>
                                updateCategory(
                                  ticketId,
                                  event.target.value as TicketCategory,
                                ),
                              "Catégorie corrigée.",
                            )
                          }
                          options={CATEGORY_OPTIONS}
                        />
                      )}
                    </div>
                  </Card>
                )}

                <Card title="Historique des statuts">
                  <AsyncBoundary
                    loading={historyQuery.loading && historyQuery.data === null}
                    error={historyQuery.error}
                    onRetry={historyQuery.reload}
                  >
                    <ol className="space-y-3 border-l-2 border-gray-200 pl-4">
                      {(historyQuery.data ?? []).map((entry) => (
                        <li key={entry.id} className="text-sm">
                          <p className="text-gray-800">
                            {entry.old_status ? (
                              <>
                                {STATUS_LABELS[entry.old_status]} →{" "}
                                <strong>
                                  {STATUS_LABELS[entry.new_status]}
                                </strong>
                              </>
                            ) : (
                              <>
                                Création :{" "}
                                <strong>
                                  {STATUS_LABELS[entry.new_status]}
                                </strong>
                              </>
                            )}
                          </p>
                          <p className="text-xs text-gray-500">
                            {entry.changed_by_name} ·{" "}
                            {formatDateTime(entry.changed_at)}
                          </p>
                        </li>
                      ))}
                    </ol>
                  </AsyncBoundary>
                </Card>
              </div>
            </div>
          </>
        )}
      </AsyncBoundary>
    </div>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-4">
      <dt className="text-gray-500">{label}</dt>
      <dd className="text-right font-medium text-gray-900">{value}</dd>
    </div>
  );
}
