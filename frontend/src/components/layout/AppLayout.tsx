import { Suspense, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { useOnlineStatus } from "../../hooks/useOnlineStatus";
import { NAV_ITEMS } from "../../routes/navigation";
import { ROLE_LABELS } from "../../utils/labels";
import { ErrorBoundary } from "../ErrorBoundary";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Spinner } from "../ui/Spinner";

export function AppLayout() {
  const { user, logout } = useAuth();
  const online = useOnlineStatus();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  if (!user) return null; // ProtectedRoute garantit qu'un utilisateur existe ; ceci rassure TypeScript

  const items = NAV_ITEMS.filter((item) => item.roles.includes(user.role));

  return (
    <div className="flex min-h-screen">
      {/* Voile sombre derrière le menu sur mobile */}
      {menuOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/40 md:hidden"
          onClick={() => setMenuOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Menu latéral */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 flex w-64 flex-col border-r border-gray-200 bg-white transition-transform duration-200 md:static md:translate-x-0 ${
          menuOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center border-b border-gray-200 px-6">
          <Link
            to="/app/dashboard"
            className="text-xl font-bold text-brand-600"
          >
            SmartConnect
          </Link>
        </div>

        <nav
          className="flex-1 space-y-1 overflow-y-auto p-4"
          aria-label="Navigation principale"
        >
          {items.map((item) => (
            <NavLink
              key={`${item.to}-${item.label}`}
              to={item.to}
              onClick={() => setMenuOpen(false)}
              className={({ isActive }) =>
                `block rounded-lg px-3 py-2 text-sm font-medium transition ${
                  isActive
                    ? "bg-brand-50 text-brand-700"
                    : "text-gray-600 hover:bg-gray-100 hover:text-gray-900"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-gray-200 p-4 text-xs text-gray-400">
          Projet PFE — les données de consommation et de facturation sont
          simulées.
        </div>
      </aside>

      {/* Colonne principale */}
      <div className="flex min-w-0 flex-1 flex-col">
        {!online && (
          <div
            role="alert"
            className="bg-amber-500 px-4 py-2 text-center text-sm font-medium text-white"
          >
            Vous êtes hors ligne : les données affichées peuvent ne plus être à
            jour.
          </div>
        )}

        <header className="sticky top-0 z-10 flex h-16 items-center justify-between gap-3 border-b border-gray-200 bg-white px-4 md:px-8">
          <button
            type="button"
            onClick={() => setMenuOpen(true)}
            className="rounded-lg p-2 text-gray-600 hover:bg-gray-100 md:hidden"
            aria-label="Ouvrir le menu"
          >
            <svg
              className="h-6 w-6"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M4 6h16M4 12h16M4 18h16"
              />
            </svg>
          </button>

          <div className="flex flex-1 items-center justify-end gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm font-medium text-gray-900">
                {user.full_name}
              </p>
              <p className="text-xs text-gray-500">{user.email}</p>
            </div>
            <Badge className="bg-brand-100 text-brand-800">
              {ROLE_LABELS[user.role]}
            </Badge>
            <Button variant="secondary" size="sm" onClick={logout}>
              Déconnexion
            </Button>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-8">
          <div className="mx-auto max-w-6xl">
            {/* key = chemin : l'écran de secours disparaît dès qu'on change de page */}
            <ErrorBoundary key={location.pathname}>
              <Suspense
                fallback={
                  <div className="flex justify-center py-12">
                    <Spinner size="lg" className="text-brand-600" />
                  </div>
                }
              >
                <Outlet />
              </Suspense>
            </ErrorBoundary>
          </div>
        </main>
      </div>
    </div>
  );
}
