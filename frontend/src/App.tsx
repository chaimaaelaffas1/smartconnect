// — table des routes
import { lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { AppLayout } from "./components/layout/AppLayout";
import { ChatPage } from "./pages/ChatPage";
import { InvoicesPage } from "./pages/client/InvoicesPage";
import { PlansPage } from "./pages/client/PlansPage";
import { DashboardPage } from "./pages/DashboardPage";
import { LoginPage } from "./pages/LoginPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RegisterPage } from "./pages/RegisterPage";
import { TicketDetailPage } from "./pages/tickets/TicketDetailPage";
import { TicketNewPage } from "./pages/tickets/TicketNewPage";
import { TicketsPage } from "./pages/tickets/TicketsPage";
import { ProtectedRoute } from "./routes/ProtectedRoute";
import { RoleRoute } from "./routes/RoleRoute";

// Pages chargées À LA DEMANDE (elles embarquent Recharts ou ne servent qu'aux administrateurs)
const UsagePage = lazy(() =>
  import("./pages/client/UsagePage").then((module) => ({
    default: module.UsagePage,
  })),
);
const AdminUsersPage = lazy(() =>
  import("./pages/admin/AdminUsersPage").then((module) => ({
    default: module.AdminUsersPage,
  })),
);
const AdminPlansPage = lazy(() =>
  import("./pages/admin/AdminPlansPage").then((module) => ({
    default: module.AdminPlansPage,
  })),
);
const AdminStatsPage = lazy(() =>
  import("./pages/admin/AdminStatsPage").then((module) => ({
    default: module.AdminStatsPage,
  })),
);
const AdminKnowledgePage = lazy(() =>
  import("./pages/admin/AdminKnowledgePage").then((module) => ({
    default: module.AdminKnowledgePage,
  })),
);

export default function App() {
  return (
    <Routes>
      {/* Routes publiques */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* Routes réservées aux utilisateurs connectés */}
      <Route element={<ProtectedRoute />}>
        <Route path="/app" element={<AppLayout />}>
          <Route index element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="profile" element={<ProfilePage />} />

          {/* Tickets : tous les rôles (le back-end filtre selon le rôle) */}
          <Route path="tickets" element={<TicketsPage />} />
          <Route path="tickets/:id" element={<TicketDetailPage />} />

          {/* Espace client */}
          <Route element={<RoleRoute allowedRoles={["client"]} />}>
            <Route path="tickets/new" element={<TicketNewPage />} />
            <Route path="plans" element={<PlansPage />} />
            <Route path="usage" element={<UsagePage />} />
            <Route path="invoices" element={<InvoicesPage />} />
            <Route path="chat" element={<ChatPage />} />
          </Route>

          {/* Espace administrateur */}
          <Route element={<RoleRoute allowedRoles={["admin"]} />}>
            <Route path="admin/users" element={<AdminUsersPage />} />
            <Route path="admin/plans" element={<AdminPlansPage />} />
            <Route path="admin/stats" element={<AdminStatsPage />} />
            <Route path="admin/knowledge" element={<AdminKnowledgePage />} />
          </Route>
        </Route>
      </Route>

      <Route path="/" element={<Navigate to="/app/dashboard" replace />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
