import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";

import { AUTH_LOGOUT_EVENT } from "../api/client";
import { getMe, login as loginRequest } from "../api/auth";
import { useToast } from "../hooks/useToast";
import type { User } from "../types";
import { tokenStorage } from "../utils/tokenStorage";
import { AuthContext } from "./auth-context";

export function AuthProvider({ children }: { children: ReactNode }) {
  const { notify } = useToast(); // ToastProvider enveloppe AuthProvider (voir main.tsx)
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(
    () => tokenStorage.getAccess() !== null,
  );

  // Copie de "user" lisible dans l'écouteur d'événement sans le recréer à chaque changement
  const userRef = useRef<User | null>(null);
  useEffect(() => {
    userRef.current = user;
  }, [user]);

  // 1) Au chargement : restaurer la session à partir du jeton stocké
  useEffect(() => {
    if (!tokenStorage.getAccess()) return;
    let cancelled = false;
    getMe()
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        tokenStorage.clear();
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // 2) Session perdue en cours d'utilisation : prévenir puis déconnecter
  useEffect(() => {
    const handleForcedLogout = () => {
      if (userRef.current !== null) {
        notify("info", "Votre session a expiré. Veuillez vous reconnecter.");
      }
      setUser(null);
    };
    window.addEventListener(AUTH_LOGOUT_EVENT, handleForcedLogout);
    return () =>
      window.removeEventListener(AUTH_LOGOUT_EVENT, handleForcedLogout);
  }, [notify]);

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

  const value = useMemo(
    () => ({ user, loading, login, logout, setUser }),
    [user, loading, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
