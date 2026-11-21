// Stockage des jetons dans le navigateur (localStorage).

const ACCESS_KEY = "smartconnect_access_token";
const REFRESH_KEY = "smartconnect_refresh_token";

function read(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null; // stockage indisponible (navigation privée stricte...)
  }
}

export const tokenStorage = {
  getAccess: (): string | null => read(ACCESS_KEY),
  getRefresh: (): string | null => read(REFRESH_KEY),
  save(accessToken: string, refreshToken: string): void {
    try {
      window.localStorage.setItem(ACCESS_KEY, accessToken);
      window.localStorage.setItem(REFRESH_KEY, refreshToken);
    } catch {
      /* ignoré : l'utilisateur devra se reconnecter à chaque visite */
    }
  },
  clear(): void {
    try {
      window.localStorage.removeItem(ACCESS_KEY);
      window.localStorage.removeItem(REFRESH_KEY);
    } catch {
      /* ignoré */
    }
  },
};
