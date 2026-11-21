import { createContext } from "react";

import type { User } from "../types";

export interface AuthContextValue {
  user: User | null;
  /** true pendant la vérification initiale de la session au chargement de l'application */
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  logout: () => void;
  /** Met à jour l'utilisateur en mémoire (ex. après modification du profil) */
  setUser: (user: User) => void;
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined);
