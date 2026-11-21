import axios from "axios";
import type { AxiosError, InternalAxiosRequestConfig } from "axios";

import type { TokenPair } from "../types";
import { tokenStorage } from "../utils/tokenStorage";

export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL;

/** Événement émis quand la session n'est plus récupérable : l'application doit déconnecter. */
export const AUTH_LOGOUT_EVENT = "smartconnect:logout";

export const apiClient = axios.create({ baseURL: API_BASE_URL, timeout: 30_000 });

// Client "nu" (sans intercepteurs) réservé au renouvellement des jetons :
// il évite qu'un échec de /auth/refresh relance lui-même un renouvellement (boucle infinie).
const bareClient = axios.create({ baseURL: API_BASE_URL, timeout: 30_000 });

// --- 1) Intercepteur de REQUÊTE : ajoute le jeton d'accès ---
apiClient.interceptors.request.use((config) => {
  const token = tokenStorage.getAccess();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// --- 2) Intercepteur de RÉPONSE : renouvelle le jeton sur 401 ---
type RetriableConfig = InternalAxiosRequestConfig & { _retry?: boolean };

// Si plusieurs requêtes échouent en même temps, on ne fait qu'UN seul renouvellement
let refreshPromise: Promise<string> | null = null;

async function refreshAccessToken(): Promise<string> {
  const refreshToken = tokenStorage.getRefresh();
  if (!refreshToken) throw new Error("Aucun jeton de rafraîchissement");
  const { data } = await bareClient.post<TokenPair>("/auth/refresh", {
    refresh_token: refreshToken,
  });
  tokenStorage.save(data.access_token, data.refresh_token);
  return data.access_token;
}

function forceLogout(): void {
  tokenStorage.clear();
  window.dispatchEvent(new Event(AUTH_LOGOUT_EVENT));
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetriableConfig | undefined;
    const url = original?.url ?? "";
    const isAuthRoute = url.includes("/auth/login") || url.includes("/auth/refresh");

    if (error.response?.status === 401 && original && !isAuthRoute) {
      // Première tentative : renouveler le jeton puis rejouer la requête
      if (!original._retry && tokenStorage.getRefresh()) {
        original._retry = true;
        try {
          refreshPromise ??= refreshAccessToken().finally(() => {
            refreshPromise = null;
          });
          const newToken = await refreshPromise;
          original.headers.Authorization = `Bearer ${newToken}`;
          return apiClient(original);
        } catch {
          // le renouvellement a échoué : on tombe sur la déconnexion ci-dessous
        }
      }
      forceLogout();
    }
    return Promise.reject(error);
  },
);
