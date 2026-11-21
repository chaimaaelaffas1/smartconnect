import { Link } from "react-router-dom";

import { listTickets } from "../../api/tickets";
import {
  PriorityBadge,
  StatusBadge,
} from "../../components/tickets/TicketBadges";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { LinkButton } from "../../components/ui/LinkButton";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard } from "../../components/ui/StatCard";
import { useAuth } from "../../hooks/useAuth";
import { useFetch } from "../../hooks/useFetch";
import type { Page, Ticket } from "../../types";
import { formatDate } from "../../utils/format";

export function AgentDashboard() {
  const { user } = useAuth();

  const unassigned = useFetch(
    () =>
      listTickets({ page: 1, page_size: 5, unassigned: true, status: "open" }),
    [],
  );
  const inProgress = useFetch(
    () =>
      listTickets({
        page: 1,
        page_size: 5,
        assigned_to_me: true,
        status: "in_progress",
      }),
    [],
  );
  const waiting = useFetch(
    () =>
      listTickets({
        page: 1,
        page_size: 1,
        assigned_to_me: true,
        status: "waiting_customer",
      }),
    [],
  );

  return (
    <div>
      <PageHeader
        title={`Bonjour ${user?.full_name ?? ""}`}
        subtitle="Voici votre file de traitement."
        actions={<LinkButton to="/app/tickets">Tous les tickets</LinkButton>}
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          label="À prendre en charge"
          value={unassigned.data ? unassigned.data.total : "…"}
          hint="Ouverts et non assignés"
        />
        <StatCard
          label="Mes tickets en cours"
          value={inProgress.data ? inProgress.data.total : "…"}
        />
        <StatCard
          label="En attente du client"
          value={waiting.data ? waiting.data.total : "…"}
          hint="Mes tickets"
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card title="Tickets à prendre en charge">
          <TicketMiniList
            query={unassigned}
            emptyText="Aucun ticket en attente de prise en charge."
          />
        </Card>
        <Card title="Mes tickets en cours">
          <TicketMiniList
            query={inProgress}
            emptyText="Aucun ticket en cours."
          />
        </Card>
      </div>
    </div>
  );
}

/** Liste compacte de tickets, partagée par les deux blocs du dashboard. */
function TicketMiniList({
  query,
  emptyText,
}: {
  query: {
    data: Page<Ticket> | null;
    loading: boolean;
    error: string | null;
    reload: () => void;
  };
  emptyText: string;
}) {
  return (
    <AsyncBoundary
      loading={query.loading && query.data === null}
      error={query.error}
      onRetry={query.reload}
    >
      {query.data && query.data.items.length > 0 ? (
        <ul className="divide-y divide-gray-100">
          {query.data.items.map((ticket) => (
            <li
              key={ticket.id}
              className="flex items-center justify-between gap-3 py-3"
            >
              <div className="min-w-0">
                <Link
                  to={`/app/tickets/${ticket.id}`}
                  className="block truncate text-sm font-medium text-gray-900 hover:text-brand-600"
                >
                  {ticket.subject}
                </Link>
                <p className="text-xs text-gray-500">
                  {ticket.reference} · {ticket.customer_name} ·{" "}
                  {formatDate(ticket.created_at)}
                </p>
              </div>
              <div className="flex shrink-0 flex-col items-end gap-1">
                <PriorityBadge priority={ticket.priority} />
                <StatusBadge status={ticket.status} />
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <EmptyState title={emptyText} />
      )}
    </AsyncBoundary>
  );
}
