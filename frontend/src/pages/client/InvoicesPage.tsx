import { useState } from "react";

import { listMyInvoices } from "../../api/billing";
import { Alert } from "../../components/ui/Alert";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Badge, SimulatedBadge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { PageHeader } from "../../components/ui/PageHeader";
import { Pagination } from "../../components/ui/Pagination";
import { Select } from "../../components/ui/Select";
import { useFetch } from "../../hooks/useFetch";
import { formatDate, formatMad, formatMonth } from "../../utils/format";
import {
  INVOICE_STATUSES,
  INVOICE_STATUS_LABELS,
  INVOICE_STATUS_STYLES,
} from "../../utils/labels";
import type { InvoiceStatus } from "../../types";

const PAGE_SIZE = 10;

const STATUS_OPTIONS = [
  { value: "", label: "Tous les statuts" },
  ...INVOICE_STATUSES.map((status) => ({
    value: status,
    label: INVOICE_STATUS_LABELS[status],
  })),
];

export function InvoicesPage() {
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState<InvoiceStatus | "">("");

  // Le tableau de dépendances relance l'appel quand la page ou le filtre changent
  const invoices = useFetch(
    () =>
      listMyInvoices({
        page,
        page_size: PAGE_SIZE,
        status: status || undefined,
      }),
    [page, status],
  );

  return (
    <div>
      <PageHeader
        title="Factures"
        subtitle="Historique de vos factures."
        actions={<SimulatedBadge />}
      />

      <Alert type="warning" className="mb-4">
        Ces factures sont <strong>simulées</strong> pour la démonstration :
        aucun paiement réel n'existe dans SmartConnect.
      </Alert>

      <Card>
        <div className="mb-4 max-w-xs">
          <Select
            label="Filtrer par statut"
            value={status}
            onChange={(event) => {
              setStatus(event.target.value as InvoiceStatus | "");
              setPage(1); // on revient à la première page quand le filtre change
            }}
            options={STATUS_OPTIONS}
          />
        </div>

        <AsyncBoundary
          loading={invoices.loading && invoices.data === null}
          error={invoices.error}
          onRetry={invoices.reload}
        >
          {invoices.data && invoices.data.items.length > 0 ? (
            <>
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200 text-sm">
                  <thead className="bg-gray-50 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
                    <tr>
                      <th className="px-3 py-3">N° de facture</th>
                      <th className="px-3 py-3">Période</th>
                      <th className="hidden px-3 py-3 md:table-cell">Ligne</th>
                      <th className="px-3 py-3 text-right">Montant</th>
                      <th className="hidden px-3 py-3 sm:table-cell">
                        Échéance
                      </th>
                      <th className="px-3 py-3">Statut</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {invoices.data.items.map((invoice) => (
                      <tr key={invoice.id}>
                        <td className="whitespace-nowrap px-3 py-3 font-medium text-gray-900">
                          {invoice.invoice_number}
                        </td>
                        <td className="whitespace-nowrap px-3 py-3 capitalize">
                          {formatMonth(invoice.period_month)}
                        </td>
                        <td className="hidden whitespace-nowrap px-3 py-3 md:table-cell">
                          {invoice.phone_number}
                        </td>
                        <td className="whitespace-nowrap px-3 py-3 text-right font-semibold">
                          {formatMad(invoice.amount_mad)}
                        </td>
                        <td className="hidden whitespace-nowrap px-3 py-3 sm:table-cell">
                          {formatDate(invoice.due_date)}
                        </td>
                        <td className="px-3 py-3">
                          <Badge
                            className={INVOICE_STATUS_STYLES[invoice.status]}
                          >
                            {INVOICE_STATUS_LABELS[invoice.status]}
                          </Badge>
                          {invoice.paid_at && (
                            <p className="mt-1 text-xs text-gray-400">
                              le {formatDate(invoice.paid_at)}
                            </p>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pagination
                page={invoices.data.page}
                pageSize={PAGE_SIZE}
                total={invoices.data.total}
                onPageChange={setPage}
              />
            </>
          ) : (
            <EmptyState
              title="Aucune facture"
              description="Aucune facture ne correspond à ce filtre."
            />
          )}
        </AsyncBoundary>
      </Card>
    </div>
  );
}
