import { Navigate, Outlet } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";
import { ForbiddenPage } from "../pages/ForbiddenPage";
import type { Role } from "../types";

interface RoleRouteProps {
  allowedRoles: Role[];
}

export function RoleRoute({ allowedRoles }: RoleRouteProps) {
  const { user } = useAuth();

  if (!user) return <Navigate to="/login" replace />;
  if (!allowedRoles.includes(user.role)) return <ForbiddenPage />; // affichée DANS la mise en page
  return <Outlet />;
}
