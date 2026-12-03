import type { KbDocument, ReindexResult } from "../types";
import { apiClient } from "./client";

export async function listKbDocuments(): Promise<KbDocument[]> {
  const { data } = await apiClient.get<KbDocument[]>("/kb/documents");
  return data;
}

export async function createKbDocument(payload: { title: string; content: string }): Promise<KbDocument> {
  const { data } = await apiClient.post<KbDocument>("/kb/documents", payload);
  return data;
}

export async function deleteKbDocument(id: number): Promise<void> {
  await apiClient.delete(`/kb/documents/${id}`);
}

// La reconstruction de l'index peut durer plusieurs secondes (calcul des embeddings)
export async function reindexKb(): Promise<ReindexResult> {
  const { data } = await apiClient.post<ReindexResult>("/kb/reindex", undefined, { timeout: 120_000 });
  return data;
}
