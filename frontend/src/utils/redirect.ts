/**
 * Valide une destination de redirection après connexion : uniquement un chemin INTERNE de l'application.
 * Empêche la « redirection ouverte » (open redirect) : //site-pirate.example, https://..., javascript:...
 */
export function safeRedirect(target: unknown, fallback = "/app/dashboard"): string {
  if (typeof target !== "string") return fallback;

  const startsInsideApp = target === "/app" || target.startsWith("/app/") || target.startsWith("/app?");
  const looksUnsafe =
    target.startsWith("//") ||                  // URL « sans schéma » : //evil.example
    target.includes("\\") ||                    // /\evil.example est interprété comme //evil.example
    // eslint-disable-next-line no-control-regex -- intentionnel : on rejette justement les caractères de contrôle
    /[\u0000-\u001f]/.test(target) ||           // caractères de contrôle
    /^[a-z][a-z0-9+.-]*:/i.test(target);        // http:, https:, javascript:, data:...

  return startsInsideApp && !looksUnsafe ? target : fallback;
}
