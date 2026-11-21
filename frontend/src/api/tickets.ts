import type {
  Page,
  Ticket,
  TicketCategory,
  TicketHistoryItem,
  TicketMessage,
  TicketPriority,
  TicketStatus,
} from "../types";
import { apiClient } from "./client";

export interface TicketListParams {
  page?: number;
  page_size?: number;
  status?: TicketStatus;
  category?: TicketCategory;
  priority?: TicketPriority;
  assigned_agent_id?: number;
  unassigned?: boolean;
  assigned_to_me?: boolean;
  q?: string;
}

// axios ignore les paramètres valant "undefined" : l'URL reste propre.
export async function listTickets(params: TicketListParams = {}): Promise<Page<Ticket>> {
  const { data } = await apiClient.get<Page<Ticket>>("/tickets", { params });
  return data;
}

export async function createTicket(payload: {
  subject: string;
  description: string;
}): Promise<Ticket> {
  const { data } = await apiClient.post<Ticket>("/tickets", payload);
  return data;
}

export async function getTicket(id: number): Promise<Ticket> {
  const { data } = await apiClient.get<Ticket>(`/tickets/${id}`);
  return data;
}

export async function listMessages(id: number): Promise<TicketMessage[]> {
  const { data } = await apiClient.get<TicketMessage[]>(`/tickets/${id}/messages`);
  return data;
}

export async function addMessage(
  id: number,
  content: string,
  isInternal: boolean,
): Promise<TicketMessage> {
  const { data } = await apiClient.post<TicketMessage>(`/tickets/${id}/messages`, {
    content,
    is_internal: isInternal,
  });
  return data;
}

export async function changeStatus(id: number, status: TicketStatus): Promise<Ticket> {
  const { data } = await apiClient.patch<Ticket>(`/tickets/${id}/status`, { status });
  return data;
}

export async function assignTicket(id: number, agentId: number | null): Promise<Ticket> {
  const { data } = await apiClient.patch<Ticket>(`/tickets/${id}/assign`, { agent_id: agentId });
  return data;
}

export async function updateCategory(id: number, category: TicketCategory): Promise<Ticket> {
  const { data } = await apiClient.patch<Ticket>(`/tickets/${id}/category`, { category });
  return data;
}

export async function getHistory(id: number): Promise<TicketHistoryItem[]> {
  const { data } = await apiClient.get<TicketHistoryItem[]>(`/tickets/${id}/history`);
  return data;
}
