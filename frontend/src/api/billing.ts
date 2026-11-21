// Forfaits, abonnements, consommation (simulée) et factures (simulées).
import type {
  Invoice,
  InvoiceStatus,
  Page,
  Plan,
  PlanPayload,
  Subscription,
  SubscriptionStatus,
  UsageHistoryItem,
  UsageSummary,
} from "../types";
import { apiClient } from "./client";

// --- Forfaits ---
export async function listPlans(includeInactive = false): Promise<Plan[]> {
  const { data } = await apiClient.get<Plan[]>("/plans", {
    params: includeInactive ? { include_inactive: true } : undefined,
  });
  return data;
}

export async function createPlan(payload: PlanPayload): Promise<Plan> {
  const { data } = await apiClient.post<Plan>("/plans", payload);
  return data;
}

export async function updatePlan(
  id: number,
  payload: Partial<PlanPayload> & { is_active?: boolean },
): Promise<Plan> {
  const { data } = await apiClient.patch<Plan>(`/plans/${id}`, payload);
  return data;
}

// --- Abonnements ---
export async function getMySubscriptions(): Promise<Subscription[]> {
  const { data } = await apiClient.get<Subscription[]>("/subscriptions/me");
  return data;
}

export async function listSubscriptions(userId?: number): Promise<Subscription[]> {
  const { data } = await apiClient.get<Subscription[]>("/subscriptions", {
    params: { user_id: userId },
  });
  return data;
}

export async function createSubscription(payload: {
  user_id: number;
  plan_id: number;
  phone_number: string;
}): Promise<Subscription> {
  const { data } = await apiClient.post<Subscription>("/subscriptions", payload);
  return data;
}

export async function updateSubscription(
  id: number,
  payload: { status?: SubscriptionStatus; plan_id?: number },
): Promise<Subscription> {
  const { data } = await apiClient.patch<Subscription>(`/subscriptions/${id}`, payload);
  return data;
}

// --- Consommation ---
export async function getMyUsage(): Promise<UsageSummary[]> {
  const { data } = await apiClient.get<UsageSummary[]>("/usage/me");
  return data;
}

export async function getMyUsageHistory(months = 6): Promise<UsageHistoryItem[]> {
  const { data } = await apiClient.get<UsageHistoryItem[]>("/usage/me/history", {
    params: { months },
  });
  return data;
}

// --- Factures ---
export interface InvoiceListParams {
  page?: number;
  page_size?: number;
  status?: InvoiceStatus;
}

export async function listMyInvoices(params: InvoiceListParams = {}): Promise<Page<Invoice>> {
  const { data } = await apiClient.get<Page<Invoice>>("/invoices/me", { params });
  return data;
}
