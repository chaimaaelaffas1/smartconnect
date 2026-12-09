import axios from "axios";
import type { AxiosError, InternalAxiosRequestConfig } from "axios";

import type { AccessToken } from "../types";
import { tokenStorage } from "../utils/tokenStorage";

export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL;

/** Événement émis quand la session n'est plus récupérable : l'application doit déconnecter. */
export const AUTH_LOGOUT_EVENT = "smartconnect:logout";

/** En-tête exigé par l'API sur les routes qui utilisent le cookie (rafraîchissement, déconnexion). */
export const CSRF_HEADERS = { "X-CSRF-Protection": "1" } as const;

// withCredentials : le navigateur envoie et reçoit le cookie HttpOnly de rafraîchissement
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30_000,
  withCredentials: true,
});

// Client "nu" (sans intercepteurs) réservé au rafraîchissement : évite une boucle infinie
const bareClient = axios.create({ baseURL: API_BASE_URL, timeout: 30_000, withCredentials: true });

// --- 1) Intercepteur de REQUÊTE : ajoute le jeton d'accès (en mémoire) ---
apiClient.interceptors.request.use((config) => {
  const token = tokenStorage.getAccess();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// --- 2) Rafraîchissement de la session ---
// Un SEUL appel à la fois : le serveur fait tourner (rotation) le jeton à chaque usage ; deux appels
// simultanés présenteraient deux fois le même cookie et déclencheraient la détection de réutilisation.
let refreshPromise: Promise<string> | null = null;

/** Obtient un nouveau jeton d'accès grâce au cookie de rafraîchissement. */
export function refreshSession(): Promise<string> {
  if (refreshPromise === null) {
    refreshPromise = bareClient
      .post<AccessToken>("/auth/refresh", undefined, { headers: CSRF_HEADERS })
      .then(({ data }) => {
        tokenStorage.setAccess(data.access_token);
        return data.access_token;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

function forceLogout(): void {
  tokenStorage.clear();
  window.dispatchEvent(new Event(AUTH_LOGOUT_EVENT));
}

// --- 3) Intercepteur de RÉPONSE : sur 401, tente UN rafraîchissement puis rejoue la requête ---
type RetriableConfig = InternalAxiosRequestConfig & { _retry?: boolean };

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetriableConfig | undefined;
    const url = original?.url ?? "";
    const isAuthRoute =
      url.includes("/auth/login") || url.includes("/auth/refresh") || url.includes("/auth/logout");

    if (error.response?.status === 401 && original && !isAuthRoute) {
      if (!original._retry) {
        original._retry = true;
        try {
          const newToken = await refreshSession();
          original.headers.Authorization = `Bearer ${newToken}`;
          return apiClient(original);
        } catch {
          // le rafraîchissement a échoué : on tombe sur la déconnexion ci-dessous
        }
      }
      forceLogout();
    }
    return Promise.reject(error);
  },
);
