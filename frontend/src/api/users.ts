// Gestion des utilisateurs — routes réservées à l'administrateur.
import type { Page, Role, User } from "../types";
import { apiClient } from "./client";

export interface UserListParams {
  page?: number;
  page_size?: number;
  role?: Role;
  is_active?: boolean;
  q?: string;
}

export async function listUsers(params: UserListParams = {}): Promise<Page<User>> {
  const { data } = await apiClient.get<Page<User>>("/users", { params });
  return data;
}

export interface UserCreatePayload {
  email: string;
  password: string;
  full_name: string;
  phone?: string | null;
  role: Role;
}

export async function createUser(payload: UserCreatePayload): Promise<User> {
  const { data } = await apiClient.post<User>("/users", payload);
  return data;
}

export interface UserUpdatePayload {
  full_name?: string;
  phone?: string | null;
  role?: Role;
  is_active?: boolean;
}

export async function updateUser(id: number, payload: UserUpdatePayload): Promise<User> {
  const { data } = await apiClient.patch<User>(`/users/${id}`, payload);
  return data;
}
