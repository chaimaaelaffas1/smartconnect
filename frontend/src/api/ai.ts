import type { ClassifyResult } from "../types";
import { apiClient } from "./client";

export async function classifyText(text: string): Promise<ClassifyResult> {
  const { data } = await apiClient.post<ClassifyResult>("/ai/classify", { text });
  return data;
}
