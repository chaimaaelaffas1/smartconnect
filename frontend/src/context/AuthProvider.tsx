import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { AUTH_LOGOUT_EVENT } from "../api/client";
import { getMe, login as loginRequest } from "../api/auth";
import type { User } from "../types";
import { tokenStorage } from "../utils/tokenStorage";
import { AuthContext } from "./auth-context";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  // Si un jeton existe, on doit vérifier la session avant d'afficher quoi que ce soit
  const [loading, setLoading] = useState<boolean>(
    () => tokenStorage.getAccess() !== null,
  );

  // 1) Au chargement : restaurer la session à partir du jeton stocké
  useEffect(() => {
    if (!tokenStorage.getAccess()) return;
    let cancelled = false;
    getMe()
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        tokenStorage.clear(); // jeton invalide et non renouvelable
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // 2) Si le client API signale une session perdue : déconnecter
  useEffect(() => {
    const handleForcedLogout = () => setUser(null);
    window.addEventListener(AUTH_LOGOUT_EVENT, handleForcedLogout);
    return () =>
      window.removeEventListener(AUTH_LOGOUT_EVENT, handleForcedLogout);
  }, []);

  const login = useCallback(
    async (email: string, password: string): Promise<User> => {
      const tokens = await loginRequest(email, password);
      tokenStorage.save(tokens.access_token, tokens.refresh_token);
      const me = await getMe();
      setUser(me);
      return me;
    },
    [],
  );

  const logout = useCallback(() => {
    tokenStorage.clear();
    setUser(null);
  }, []);

  // useMemo : l'objet n'est recréé que si une de ses valeurs change (évite des rendus inutiles)
  const value = useMemo(
    () => ({ user, loading, login, logout, setUser }),
    [user, loading, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
