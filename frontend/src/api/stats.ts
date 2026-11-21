import type { AgentWorkload, CountItem, DayCount, OverviewStats } from "../types";
import { apiClient } from "./client";

export async function getOverview(): Promise<OverviewStats> {
  const { data } = await apiClient.get<OverviewStats>("/stats/overview");
  return data;
}

export async function getTicketsByStatus(): Promise<CountItem[]> {
  const { data } = await apiClient.get<CountItem[]>("/stats/tickets-by-status");
  return data;
}

export async function getTicketsByCategory(): Promise<CountItem[]> {
  const { data } = await apiClient.get<CountItem[]>("/stats/tickets-by-category");
  return data;
}

export async function getTicketsPerDay(days = 30): Promise<DayCount[]> {
  const { data } = await apiClient.get<DayCount[]>("/stats/tickets-per-day", {
    params: { days },
  });
  return data;
}

export async function getAgentsWorkload(): Promise<AgentWorkload[]> {
  const { data } = await apiClient.get<AgentWorkload[]>("/stats/agents-workload");
  return data;
}
