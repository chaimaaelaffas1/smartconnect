import { Link } from "react-router-dom";

import { getMyUsage, listMyInvoices } from "../../api/billing";
import { listTickets } from "../../api/tickets";
import { StatusBadge } from "../../components/tickets/TicketBadges";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Badge, SimulatedBadge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { LinkButton } from "../../components/ui/LinkButton";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard } from "../../components/ui/StatCard";
import { UsageLineCard } from "../../components/usage/UsageLineCard";
import { useAuth } from "../../hooks/useAuth";
import { useFetch } from "../../hooks/useFetch";
import { formatDate, formatMad, formatMonth } from "../../utils/format";
import {
  INVOICE_STATUS_LABELS,
  INVOICE_STATUS_STYLES,
} from "../../utils/labels";

export function ClientDashboard() {
  const { user } = useAuth();

  // Plusieurs appels indépendants : chaque bloc de la page se charge à son rythme
  const usage = useFetch(() => getMyUsage(), []);
  const pendingInvoices = useFetch(
    () => listMyInvoices({ page: 1, page_size: 1, status: "pending" }),
    [],
  );
  const overdueInvoices = useFetch(
    () => listMyInvoices({ page: 1, page_size: 1, status: "overdue" }),
    [],
  );
  const recentInvoices = useFetch(
    () => listMyInvoices({ page: 1, page_size: 3 }),
    [],
  );
  const tickets = useFetch(() => listTickets({ page: 1, page_size: 5 }), []);

  const toPay =
    pendingInvoices.data !== null && overdueInvoices.data !== null
      ? pendingInvoices.data.total + overdueInvoices.data.total
      : "…";

  return (
    <div>
      <PageHeader
        title={`Bonjour ${user?.full_name ?? ""}`}
        subtitle="Voici le résumé de votre espace client."
        actions={
          <LinkButton to="/app/tickets/new">Nouvelle réclamation</LinkButton>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          label="Lignes actives"
          value={usage.data ? usage.data.length : "…"}
        />
        <StatCard
          label="Factures à régler"
          value={toPay}
          hint="En attente ou en retard"
        />
        <StatCard
          label="Réclamations"
          value={tickets.data ? tickets.data.total : "…"}
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card
          title="Consommation du mois"
          action={<SimulatedBadge />}
          className="lg:col-span-2"
        >
          <AsyncBoundary
            loading={usage.loading && usage.data === null}
            error={usage.error}
            onRetry={usage.reload}
          >
            {usage.data && usage.data.length > 0 ? (
              <div className="grid gap-4 md:grid-cols-2">
                {usage.data.map((line) => (
                  <UsageLineCard key={line.subscription_id} usage={line} />
                ))}
              </div>
            ) : (
              <EmptyState
                title="Aucun abonnement"
                description="Aucune ligne n'est associée à votre compte."
              />
            )}
          </AsyncBoundary>
        </Card>

        <Card
          title="Mes réclamations récentes"
          action={
            <Link
              to="/app/tickets"
              className="text-sm font-medium text-brand-600 hover:underline"
            >
              Tout voir
            </Link>
          }
        >
          <AsyncBoundary
            loading={tickets.loading && tickets.data === null}
            error={tickets.error}
            onRetry={tickets.reload}
          >
            {tickets.data && tickets.data.items.length > 0 ? (
              <ul className="divide-y divide-gray-100">
                {tickets.data.items.map((ticket) => (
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
                        {ticket.reference} · {formatDate(ticket.created_at)}
                      </p>
                    </div>
                    <StatusBadge status={ticket.status} />
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState
                title="Aucune réclamation"
                description="Vous n'avez encore déposé aucune réclamation."
              />
            )}
          </AsyncBoundary>
        </Card>

        <Card
          title="Dernières factures"
          action={
            <div className="flex items-center gap-3">
              <SimulatedBadge />
              <Link
                to="/app/invoices"
                className="text-sm font-medium text-brand-600 hover:underline"
              >
                Tout voir
              </Link>
            </div>
          }
        >
          <AsyncBoundary
            loading={recentInvoices.loading && recentInvoices.data === null}
            error={recentInvoices.error}
            onRetry={recentInvoices.reload}
          >
            {recentInvoices.data && recentInvoices.data.items.length > 0 ? (
              <ul className="divide-y divide-gray-100">
                {recentInvoices.data.items.map((invoice) => (
                  <li
                    key={invoice.id}
                    className="flex items-center justify-between gap-3 py-3"
                  >
                    <div>
                      <p className="text-sm font-medium capitalize text-gray-900">
                        {formatMonth(invoice.period_month)}
                      </p>
                      <p className="text-xs text-gray-500">
                        {invoice.invoice_number}
                      </p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-sm font-semibold text-gray-900">
                        {formatMad(invoice.amount_mad)}
                      </span>
                      <Badge className={INVOICE_STATUS_STYLES[invoice.status]}>
                        {INVOICE_STATUS_LABELS[invoice.status]}
                      </Badge>
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState title="Aucune facture" />
            )}
          </AsyncBoundary>
        </Card>
      </div>
    </div>
  );
}
