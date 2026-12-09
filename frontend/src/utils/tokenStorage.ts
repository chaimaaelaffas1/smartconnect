// Le jeton d'accès vit UNIQUEMENT en mémoire (variable de ce module).
// Il n'est jamais écrit dans localStorage ni sessionStorage : un script qui lirait le stockage du
// navigateur n'y trouverait rien. Il disparaît au rechargement de la page : la session est alors
// restaurée silencieusement grâce au cookie HttpOnly de rafraîchissement (voir AuthProvider).

let accessToken: string | null = null;

export const tokenStorage = {
  getAccess: (): string | null => accessToken,
  setAccess(token: string | null): void {
    accessToken = token;
  },
  clear(): void {
    accessToken = null;
  },
};
