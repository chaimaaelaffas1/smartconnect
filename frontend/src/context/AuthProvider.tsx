import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";

import { AUTH_LOGOUT_EVENT, refreshSession } from "../api/client";
import {
  getMe,
  login as loginRequest,
  logout as logoutRequest,
} from "../api/auth";
import { useToast } from "../hooks/useToast";
import type { User } from "../types";
import { tokenStorage } from "../utils/tokenStorage";
import { AuthContext } from "./auth-context";

export function AuthProvider({ children }: { children: ReactNode }) {
  const { notify } = useToast(); // ToastProvider enveloppe AuthProvider (voir main.tsx)
  const [user, setUser] = useState<User | null>(null);
  // true tant qu'on ne sait pas si une session existe (restauration par le cookie)
  const [loading, setLoading] = useState<boolean>(true);

  // Copie de "user" lisible dans l'écouteur d'événement sans le recréer à chaque changement
  const userRef = useRef<User | null>(null);
  useEffect(() => {
    userRef.current = user;
  }, [user]);

  // 1) Au chargement : tenter de restaurer la session grâce au cookie HttpOnly.
  //    Un 401 ici est NORMAL pour un visiteur non connecté (visible dans l'onglet Réseau).
  //    refreshSession() partage un seul appel : le double déclenchement de StrictMode en développement
  //    ne fait donc PAS tourner deux fois le même jeton.
  useEffect(() => {
    let cancelled = false;
    refreshSession()
      .then(() => getMe())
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
      const token = await loginRequest(email, password);
      tokenStorage.setAccess(token.access_token);
      const me = await getMe();
      setUser(me);
      return me;
    },
    [],
  );

  const logout = useCallback(() => {
    // Révocation côté serveur (au mieux : si le réseau est coupé, on se déconnecte quand même ici)
    void logoutRequest().catch(() => undefined);
    tokenStorage.clear();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, loading, login, logout, setUser }),
    [user, loading, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
