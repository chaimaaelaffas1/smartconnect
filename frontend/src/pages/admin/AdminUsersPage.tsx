import { useState } from "react";
import type { FormEvent } from "react";

import { listUsers, updateUser } from "../../api/users";
import { UserFormModal } from "../../components/admin/UserFormModal";
import { UserSubscriptionsModal } from "../../components/admin/UserSubscriptionsModal";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { Input } from "../../components/ui/Input";
import { PageHeader } from "../../components/ui/PageHeader";
import { Pagination } from "../../components/ui/Pagination";
import { Select } from "../../components/ui/Select";
import { useAuth } from "../../hooks/useAuth";
import { useFetch } from "../../hooks/useFetch";
import { useToast } from "../../hooks/useToast";
import type { Role, User } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import { formatDate } from "../../utils/format";
import { ROLES, ROLE_LABELS } from "../../utils/labels";

const PAGE_SIZE = 10;

const ROLE_OPTIONS = [
  { value: "", label: "Tous les rôles" },
  ...ROLES.map((role) => ({ value: role, label: ROLE_LABELS[role] })),
];
const ACTIVE_OPTIONS = [
  { value: "", label: "Tous les états" },
  { value: "true", label: "Comptes actifs" },
  { value: "false", label: "Comptes désactivés" },
];

export function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const { notify } = useToast();

  const [page, setPage] = useState(1);
  const [role, setRole] = useState<Role | "">("");
  const [active, setActive] = useState<"" | "true" | "false">("");
  const [searchInput, setSearchInput] = useState("");
  const [query, setQuery] = useState("");

  // État des modales : une seule est ouverte à la fois
  const [creating, setCreating] = useState(false);
  const [editing, setEditing] = useState<User | null>(null);
  const [subscriptionsUser, setSubscriptionsUser] = useState<User | null>(null);

  const users = useFetch(
    () =>
      listUsers({
        page,
        page_size: PAGE_SIZE,
        role: role || undefined,
        is_active: active === "" ? undefined : active === "true",
        q: query || undefined,
      }),
    [page, role, active, query],
  );

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setQuery(searchInput.trim());
    setPage(1);
  }

  async function toggleActive(target: User) {
    const action = target.is_active ? "désactiver" : "réactiver";
    if (
      !window.confirm(
        `Voulez-vous ${action} le compte de ${target.full_name} ?`,
      )
    )
      return;
    try {
      await updateUser(target.id, { is_active: !target.is_active });
      notify(
        "success",
        `Compte ${target.is_active ? "désactivé" : "réactivé"}.`,
      );
      users.reload();
    } catch (error) {
      notify("error", getErrorMessage(error)); // ex. impossible de désactiver son propre compte
    }
  }

  return (
    <div>
      <PageHeader
        title="Utilisateurs"
        subtitle="Gérez les comptes clients, agents et administrateurs."
        actions={
          <Button onClick={() => setCreating(true)}>Nouvel utilisateur</Button>
        }
      />

      <Card className="mb-6">
        <form
          onSubmit={handleSearch}
          className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          <Input
            label="Recherche (nom ou e-mail)"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
          />
          <Select
            label="Rôle"
            value={role}
            onChange={(event) => {
              setRole(event.target.value as Role | "");
              setPage(1);
            }}
            options={ROLE_OPTIONS}
          />
          <Select
            label="État"
            value={active}
            onChange={(event) => {
              setActive(event.target.value as "" | "true" | "false");
              setPage(1);
            }}
            options={ACTIVE_OPTIONS}
          />
          <div className="flex items-end">
            <Button type="submit">Rechercher</Button>
          </div>
        </form>
      </Card>

      <AsyncBoundary
        loading={users.loading && users.data === null}
        error={users.error}
        onRetry={users.reload}
      >
        {users.data && users.data.items.length > 0 ? (
          <Card>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200 text-sm">
                <thead className="bg-gray-50 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
                  <tr>
                    <th className="px-3 py-3">Nom</th>
                    <th className="hidden px-3 py-3 sm:table-cell">E-mail</th>
                    <th className="px-3 py-3">Rôle</th>
                    <th className="px-3 py-3">État</th>
                    <th className="hidden px-3 py-3 lg:table-cell">Créé le</th>
                    <th className="px-3 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {users.data.items.map((item) => (
                    <tr key={item.id} className="hover:bg-gray-50">
                      <td className="whitespace-nowrap px-3 py-3 font-medium text-gray-900">
                        {item.full_name}
                      </td>
                      <td className="hidden whitespace-nowrap px-3 py-3 text-gray-600 sm:table-cell">
                        {item.email}
                      </td>
                      <td className="px-3 py-3">
                        <Badge className="bg-brand-50 text-brand-700">
                          {ROLE_LABELS[item.role]}
                        </Badge>
                      </td>
                      <td className="px-3 py-3">
                        <Badge
                          className={
                            item.is_active
                              ? "bg-green-100 text-green-800"
                              : "bg-gray-200 text-gray-700"
                          }
                        >
                          {item.is_active ? "Actif" : "Désactivé"}
                        </Badge>
                      </td>
                      <td className="hidden whitespace-nowrap px-3 py-3 text-gray-500 lg:table-cell">
                        {formatDate(item.created_at)}
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex flex-wrap justify-end gap-2">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => setEditing(item)}
                          >
                            Modifier
                          </Button>
                          {item.role === "client" && (
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() => setSubscriptionsUser(item)}
                            >
                              Abonnements
                            </Button>
                          )}
                          <Button
                            size="sm"
                            variant={item.is_active ? "danger" : "secondary"}
                            disabled={item.id === currentUser?.id}
                            onClick={() => void toggleActive(item)}
                            title={
                              item.id === currentUser?.id
                                ? "Vous ne pouvez pas modifier votre propre état"
                                : undefined
                            }
                          >
                            {item.is_active ? "Désactiver" : "Réactiver"}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination
              page={users.data.page}
              pageSize={PAGE_SIZE}
              total={users.data.total}
              onPageChange={setPage}
            />
          </Card>
        ) : (
          <EmptyState
            title="Aucun utilisateur"
            description="Aucun compte ne correspond à vos critères."
          />
        )}
      </AsyncBoundary>

      {/* Modales : montées seulement quand nécessaire ; "key" force une réinitialisation à chaque ouverture */}
      {creating && (
        <UserFormModal
          key="create"
          user={null}
          onClose={() => setCreating(false)}
          onSaved={() => {
            setCreating(false);
            users.reload();
          }}
        />
      )}
      {editing && (
        <UserFormModal
          key={editing.id}
          user={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            users.reload();
          }}
        />
      )}
      {subscriptionsUser && (
        <UserSubscriptionsModal
          key={subscriptionsUser.id}
          user={subscriptionsUser}
          onClose={() => setSubscriptionsUser(null)}
        />
      )}
    </div>
  );
}
