import axios from "axios";

// Noms de champs de l'API -> libellés affichés à l'utilisateur
const FIELD_LABELS: Record<string, string> = {
  email: "E-mail",
  username: "E-mail",
  password: "Mot de passe",
  current_password: "Mot de passe actuel",
  new_password: "Nouveau mot de passe",
  full_name: "Nom complet",
  phone: "Téléphone",
  phone_number: "Numéro",
  subject: "Sujet",
  description: "Description",
  content: "Message",
  name: "Nom",
  text: "Texte",
  q: "Recherche",
  page: "Page",
  page_size: "Taille de page",
  days: "Période",
  months: "Nombre de mois",
  monthly_price_mad: "Prix mensuel",
  data_gb: "Data",
  voice_minutes: "Minutes d'appels",
  sms_count: "SMS",
  body: "",

};

function formatValidationIssue(issue: unknown): string {
  if (typeof issue !== "object" || issue === null) return "Données invalides.";
  const { loc, msg } = issue as { loc?: unknown; msg?: unknown };
  // loc ressemble à ["body", "password"] : le dernier élément est le nom du champ
  const field = Array.isArray(loc) ? String(loc[loc.length - 1]) : "";
  const label = FIELD_LABELS[field] ?? field;
  // Depuis la phase 05 le back-end renvoie déjà des messages français ; ce nettoyage reste
  // utile si une ancienne version de l'API répond encore avec le préfixe de Pydantic.
  const message = typeof msg === "string" ? msg.replace(/^Value error, /, "") : "valeur invalide";
  return label ? `${label} : ${message}` : message;
}

/** Code HTTP de l'erreur, ou null si le serveur n'a pas répondu (réseau coupé, API arrêtée). */
export function getErrorStatus(error: unknown): number | null {
  return axios.isAxiosError(error) ? (error.response?.status ?? null) : null;
}

/** Transforme n'importe quelle erreur en message affichable à l'utilisateur. */
export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) {
      return "Impossible de joindre le serveur. Vérifiez votre connexion et que l'API est démarrée.";
    }
    const detail = (error.response.data as { detail?: unknown } | undefined)?.detail;
    // Cas normal : {"detail": "texte"} (le texte des erreurs 500 contient la référence de l'incident)
    if (typeof detail === "string") return detail;
    // Erreurs de validation 422 : liste d'objets {loc, msg, type}
    if (Array.isArray(detail)) return detail.map(formatValidationIssue).join(" ");
    if (error.response.status >= 500) return "Erreur du serveur. Réessayez dans un instant.";
    return `Erreur ${error.response.status}.`;
  }
  return "Une erreur inattendue est survenue.";
}
