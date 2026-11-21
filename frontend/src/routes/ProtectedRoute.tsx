import { Navigate, Outlet, useLocation } from "react-router-dom";

import { FullPageSpinner } from "../components/ui/Spinner";
import { useAuth } from "../hooks/useAuth";

export function ProtectedRoute() {
  const { user, loading } = useAuth();
  const location = useLocation();

  // Session en cours de vérification (jeton trouvé au démarrage) : on attend
  if (loading) return <FullPageSpinner />;

  if (!user) {
    // "state.from" permet de revenir à la page demandée après la connexion
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location.pathname + location.search }}
      />
    );
  }

  return <Outlet />;
}
