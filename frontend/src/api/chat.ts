import type { ChatResponse, ChatSessionDetail, ChatSessionSummary } from "../types";
import { apiClient } from "./client";

// Une génération sur un petit PC peut être longue : on autorise 150 s (30 s par défaut ailleurs),
// soit plus que le délai du Back-End (120 s).
const CHAT_TIMEOUT_MS = 150_000;

export async function sendChatMessage(message: string, sessionId: number | null): Promise<ChatResponse> {
  const { data } = await apiClient.post<ChatResponse>(
    "/chat",
    { session_id: sessionId, message },
    { timeout: CHAT_TIMEOUT_MS },
  );
  return data;
}

export async function listChatSessions(): Promise<ChatSessionSummary[]> {
  const { data } = await apiClient.get<ChatSessionSummary[]>("/chat/sessions");
  return data;
}

export async function getChatSession(id: number): Promise<ChatSessionDetail> {
  const { data } = await apiClient.get<ChatSessionDetail>(`/chat/sessions/${id}`);
  return data;
}

export async function deleteChatSession(id: number): Promise<void> {
  await apiClient.delete(`/chat/sessions/${id}`);
}
