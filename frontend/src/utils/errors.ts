import axios from "axios";

// Noms de champs de l'API -> libellés affichés
const FIELD_LABELS: Record<string, string> = {
  email: "E-mail",
  password: "Mot de passe",
  new_password: "Nouveau mot de passe",
  full_name: "Nom complet",
  phone: "Téléphone",
  subject: "Sujet",
  description: "Description",
  content: "Message",
  name: "Nom",
  phone_number: "Numéro",
};

function formatValidationIssue(issue: unknown): string {
  if (typeof issue !== "object" || issue === null) return "Données invalides.";
  const { loc, msg } = issue as { loc?: unknown; msg?: unknown };
  // loc ressemble à ["body", "password"] : le dernier élément est le nom du champ
  const field = Array.isArray(loc) ? String(loc[loc.length - 1]) : "";
  const label = FIELD_LABELS[field] ?? field;
  // Pydantic préfixe nos messages personnalisés par "Value error, "
  const message = typeof msg === "string" ? msg.replace(/^Value error, /, "") : "valeur invalide";
  return label ? `${label} : ${message}` : message;
}

/** Transforme n'importe quelle erreur en message affichable à l'utilisateur. */
export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) {
      return "Impossible de joindre le serveur. Vérifiez que l'API est démarrée.";
    }
    const detail = (error.response.data as { detail?: unknown } | undefined)?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map(formatValidationIssue).join(" ");
    if (error.response.status >= 500) return "Erreur du serveur. Réessayez dans un instant.";
    return `Erreur ${error.response.status}.`;
  }
  return "Une erreur inattendue est survenue.";
}
