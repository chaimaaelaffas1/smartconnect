import { useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";

import { listTickets } from "../../api/tickets";
import {
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
} from "../../components/tickets/TicketBadges";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { Input } from "../../components/ui/Input";
import { LinkButton } from "../../components/ui/LinkButton";
import { PageHeader } from "../../components/ui/PageHeader";
import { Pagination } from "../../components/ui/Pagination";
import { Select } from "../../components/ui/Select";
import { useAuth } from "../../hooks/useAuth";
import { useFetch } from "../../hooks/useFetch";
import type { TicketCategory, TicketPriority, TicketStatus } from "../../types";
import { formatDate } from "../../utils/format";
import {
  CATEGORY_LABELS,
  PRIORITY_LABELS,
  STATUS_LABELS,
  TICKET_CATEGORIES,
  TICKET_PRIORITIES,
  TICKET_STATUSES,
} from "../../utils/labels";
import { isStaffRole } from "../../utils/ticketRules";

const PAGE_SIZE = 10;

type Assignment = "all" | "unassigned" | "mine";

const STATUS_OPTIONS = [
  { value: "", label: "Tous les statuts" },
  ...TICKET_STATUSES.map((value) => ({ value, label: STATUS_LABELS[value] })),
];
const CATEGORY_OPTIONS = [
  { value: "", label: "Toutes les catégories" },
  ...TICKET_CATEGORIES.map((value) => ({
    value,
    label: CATEGORY_LABELS[value],
  })),
];
const PRIORITY_OPTIONS = [
  { value: "", label: "Toutes les priorités" },
  ...TICKET_PRIORITIES.map((value) => ({
    value,
    label: PRIORITY_LABELS[value],
  })),
];
const ASSIGNMENT_OPTIONS = [
  { value: "all", label: "Tous les tickets" },
  { value: "unassigned", label: "Non assignés" },
  { value: "mine", label: "Assignés à moi" },
];

export function TicketsPage() {
  const { user } = useAuth();
  const isStaff = isStaffRole(user?.role);

  const [page, setPage] = useState(1);
  const [status, setStatus] = useState<TicketStatus | "">("");
  const [category, setCategory] = useState<TicketCategory | "">("");
  const [priority, setPriority] = useState<TicketPriority | "">("");
  const [assignment, setAssignment] = useState<Assignment>("all");
  const [searchInput, setSearchInput] = useState(""); // ce que l'utilisateur tape
  const [query, setQuery] = useState(""); // la recherche réellement appliquée (après validation)

  const tickets = useFetch(
    () =>
      listTickets({
        page,
        page_size: PAGE_SIZE,
        status: status || undefined,
        category: category || undefined,
        priority: priority || undefined,
        unassigned: isStaff && assignment === "unassigned" ? true : undefined,
        assigned_to_me: isStaff && assignment === "mine" ? true : undefined,
        q: query || undefined,
      }),
    [page, status, category, priority, assignment, query, isStaff],
  );

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setQuery(searchInput.trim());
    setPage(1);
  }

  function resetFilters() {
    setStatus("");
    setCategory("");
    setPriority("");
    setAssignment("all");
    setSearchInput("");
    setQuery("");
    setPage(1);
  }

  return (
    <div>
      <PageHeader
        title={isStaff ? "Tickets" : "Mes réclamations"}
        subtitle={
          isStaff
            ? "Tous les tickets de la plateforme."
            : "Suivez l'état de vos demandes."
        }
        actions={
          user?.role === "client" ? (
            <LinkButton to="/app/tickets/new">Nouvelle réclamation</LinkButton>
          ) : undefined
        }
      />

      <Card className="mb-6">
        <form
          onSubmit={handleSearch}
          className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          <Input
            label="Recherche (référence ou sujet)"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="TCK-… ou mot du sujet"
            maxLength={100}
            className="sm:col-span-2 lg:col-span-2"
          />
          <Select
            label="Statut"
            value={status}
            onChange={(event) => {
              setStatus(event.target.value as TicketStatus | "");
              setPage(1);
            }}
            options={STATUS_OPTIONS}
          />
          <Select
            label="Catégorie"
            value={category}
            onChange={(event) => {
              setCategory(event.target.value as TicketCategory | "");
              setPage(1);
            }}
            options={CATEGORY_OPTIONS}
          />
          <Select
            label="Priorité"
            value={priority}
            onChange={(event) => {
              setPriority(event.target.value as TicketPriority | "");
              setPage(1);
            }}
            options={PRIORITY_OPTIONS}
          />
          {isStaff && (
            <Select
              label="Assignation"
              value={assignment}
              onChange={(event) => {
                setAssignment(event.target.value as Assignment);
                setPage(1);
              }}
              options={ASSIGNMENT_OPTIONS}
            />
          )}
          <div className="flex items-end gap-2">
            <Button type="submit">Rechercher</Button>
            <Button variant="secondary" onClick={resetFilters}>
              Réinitialiser
            </Button>
          </div>
        </form>
      </Card>

      <AsyncBoundary
        loading={tickets.loading && tickets.data === null}
        error={tickets.error}
        onRetry={tickets.reload}
      >
        {tickets.data && tickets.data.items.length > 0 ? (
          <Card>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200 text-sm">
                <thead className="bg-gray-50 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
                  <tr>
                    <th className="px-3 py-3">Référence</th>
                    <th className="px-3 py-3">Sujet</th>
                    <th className="hidden px-3 py-3 md:table-cell">
                      Catégorie
                    </th>
                    <th className="px-3 py-3">Priorité</th>
                    <th className="px-3 py-3">Statut</th>
                    {isStaff && (
                      <th className="hidden px-3 py-3 lg:table-cell">Client</th>
                    )}
                    {isStaff && (
                      <th className="hidden px-3 py-3 lg:table-cell">Agent</th>
                    )}
                    <th className="hidden px-3 py-3 md:table-cell">Créé le</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {tickets.data.items.map((ticket) => (
                    <tr key={ticket.id} className="hover:bg-gray-50">
                      <td className="whitespace-nowrap px-3 py-3 font-mono text-xs text-gray-600">
                        {ticket.reference}
                      </td>
                      <td className="max-w-xs px-3 py-3">
                        <Link
                          to={`/app/tickets/${ticket.id}`}
                          className="block truncate font-medium text-gray-900 hover:text-brand-600"
                        >
                          {ticket.subject}
                        </Link>
                      </td>
                      <td className="hidden px-3 py-3 md:table-cell">
                        <CategoryBadge category={ticket.category} />
                      </td>
                      <td className="px-3 py-3">
                        <PriorityBadge priority={ticket.priority} />
                      </td>
                      <td className="px-3 py-3">
                        <StatusBadge status={ticket.status} />
                      </td>
                      {isStaff && (
                        <td className="hidden whitespace-nowrap px-3 py-3 lg:table-cell">
                          {ticket.customer_name}
                        </td>
                      )}
                      {isStaff && (
                        <td className="hidden whitespace-nowrap px-3 py-3 text-gray-500 lg:table-cell">
                          {ticket.assigned_agent_name ?? "—"}
                        </td>
                      )}
                      <td className="hidden whitespace-nowrap px-3 py-3 text-gray-500 md:table-cell">
                        {formatDate(ticket.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination
              page={tickets.data.page}
              pageSize={PAGE_SIZE}
              total={tickets.data.total}
              onPageChange={setPage}
            />
          </Card>
        ) : (
          <EmptyState
            title="Aucun ticket"
            description="Aucun ticket ne correspond à vos critères."
            action={
              user?.role === "client" ? (
                <LinkButton to="/app/tickets/new">
                  Déposer une réclamation
                </LinkButton>
              ) : undefined
            }
          />
        )}
      </AsyncBoundary>
    </div>
  );
}
