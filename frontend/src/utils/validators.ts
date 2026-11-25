// Chaque fonction retourne un message d'erreur, ou null si la valeur est valide.

export function validateRequired(value: string, label: string): string | null {
  return value.trim() === "" ? `${label} est obligatoire.` : null;
}

export function validateEmail(value: string): string | null {
  const email = value.trim();
  if (email === "") return "L'e-mail est obligatoire.";
  // Vérification volontairement simple ; le serveur fait la validation complète
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return "L'adresse e-mail n'est pas valide.";
  return null;
}

/** Mêmes règles que le back-end : 8+ caractères, minuscule, majuscule, chiffre, 72 octets maximum. */
export function validatePassword(value: string): string | null {
  if (value.length < 8) return "Le mot de passe doit contenir au moins 8 caractères.";
  // bcrypt (back-end) ne traite que 72 OCTETS : on mesure en octets UTF-8, pas en caractères
  if (new TextEncoder().encode(value).length > 72) {
    return "Le mot de passe est trop long (72 octets maximum).";
  }
  if (!/[a-z]/.test(value)) return "Le mot de passe doit contenir une minuscule.";
  if (!/[A-Z]/.test(value)) return "Le mot de passe doit contenir une majuscule.";
  if (!/[0-9]/.test(value)) return "Le mot de passe doit contenir un chiffre.";
  return null;
}


/** Téléphone facultatif : vide accepté ; sinon 8 à 20 chiffres/espaces, "+" au début possible. */
export function validatePhone(value: string): string | null {
  if (value.trim() === "") return null;
  return /^\+?[0-9 ]{8,20}$/.test(value.trim())
    ? null
    : "Le téléphone doit contenir 8 à 20 chiffres (ex. 0612345678).";
}

export function validateLength(
  value: string,
  label: string,
  min: number,
  max: number,
): string | null {
  const length = value.trim().length;
  if (length < min) return `${label} doit contenir au moins ${min} caractères.`;
  if (length > max) return `${label} ne doit pas dépasser ${max} caractères.`;
  return null;
}
