import type { CategorySource } from "../types";

/** Sous ce niveau de confiance, la catégorie proposée par l'IA doit être vérifiée (voir backend/app/ai/classifier.py). */
export const AI_REVIEW_THRESHOLD = 0.6;

export function needsReview(source: CategorySource, confidence: number | null): boolean {
  return source === "ai" && confidence !== null && confidence < AI_REVIEW_THRESHOLD;
}
