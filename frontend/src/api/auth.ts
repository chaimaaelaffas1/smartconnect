import type { AccessToken, RegisterPayload, User } from "../types";
import { CSRF_HEADERS, apiClient } from "./client";

/**
 * Connexion. L'API attend un FORMULAIRE (application/x-www-form-urlencoded)
 * avec les champs "username" (= l'e-mail) et "password" — pas du JSON.
 * La réponse contient le jeton d'accès ; le cookie de rafraîchissement est posé par le navigateur.
 */
export async function login(email: string, password: string): Promise<AccessToken> {
  const body = new URLSearchParams();
  body.set("username", email.trim());
  body.set("password", password);
  const { data } = await apiClient.post<AccessToken>("/auth/login", body, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return data;
}

/** Révoque la session côté serveur et supprime le cookie. */
export async function logout(): Promise<void> {
  await apiClient.post("/auth/logout", undefined, { headers: CSRF_HEADERS });
}

export async function register(payload: RegisterPayload): Promise<User> {
  const { data } = await apiClient.post<User>("/auth/register", payload);
  return data;
}

export async function getMe(): Promise<User> {
  const { data } = await apiClient.get<User>("/auth/me");
  return data;
}

export async function updateMe(payload: {
  full_name?: string;
  phone?: string | null;
}): Promise<User> {
  const { data } = await apiClient.patch<User>("/auth/me", payload);
  return data;
}

export async function changePassword(
  currentPassword: string,
  newPassword: string,
): Promise<void> {
  await apiClient.post("/auth/change-password", {
    current_password: currentPassword,
    new_password: newPassword,
  });
}
