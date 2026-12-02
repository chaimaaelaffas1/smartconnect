"""
Évalue la RECHERCHE de la base de connaissances et aide à calibrer RAG_MIN_SCORE.
Travaille directement sur les fichiers knowledge_base/*.md (ni PostgreSQL, ni écriture sur disque).

Usage (depuis backend, venv activé) :
    python -m ai_training.evaluate_rag                  # mode défini par RAG_MODE
    python -m ai_training.evaluate_rag --mode tfidf     # comparer les deux moteurs
    python -m ai_training.evaluate_rag --mode embeddings
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from app.ai.kb_files import load_kb_files
from app.ai.rag import EmbeddingRetriever, TfidfRetriever, chunk_document
from app.core.config import settings

HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "data" / "rag_questions.csv"
REPORTS_DIR = HERE / "reports"
TOP_K = 5


def build_retriever(mode: str):
    chunks = []
    for file in load_kb_files():
        chunks.extend(chunk_document(file.title, file.content, None, file.source))
    retriever = (
        TfidfRetriever() if mode == "tfidf" else EmbeddingRetriever(None, "evaluation")
    )
    retriever.rebuild(chunks)
    print(f"Moteur : {mode} — {retriever.count()} morceaux indexés.")
    return retriever


def ranked_sources(passages) -> list[str]:
    """Documents dans l'ordre de pertinence, sans doublon (un document peut avoir plusieurs morceaux)."""
    seen: list[str] = []
    for passage in passages:
        source = passage.source or ""
        if source not in seen:
            seen.append(source)
    return seen


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Évalue la recherche de la base de connaissances."
    )
    parser.add_argument(
        "--mode", choices=["embeddings", "tfidf"], default=settings.rag_mode
    )
    args = parser.parse_args()

    with QUESTIONS.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    retriever = build_retriever(args.mode)

    in_scope_top1: list[float] = []
    out_scope_top1: list[float] = []
    hit1 = hit3 = 0
    reciprocal_ranks: list[float] = []
    misses: list[tuple[str, str, str]] = []

    for row in rows:
        passages = retriever.search(row["question"], TOP_K)
        top_score = passages[0].score if passages else 0.0
        expected = row["expected"]

        if not expected:  # hors périmètre
            out_scope_top1.append(top_score)
            continue

        in_scope_top1.append(top_score)
        sources = ranked_sources(passages)
        target = f"knowledge_base/{expected}.md"
        rank = sources.index(target) + 1 if target in sources else None
        hit1 += int(rank == 1)
        hit3 += int(rank is not None and rank <= 3)
        reciprocal_ranks.append(1 / rank if rank else 0.0)
        if rank != 1:
            misses.append((row["question"], expected, sources[0] if sources else "—"))

    n = len(in_scope_top1)
    print(f"\n=== Qualité de la recherche ({n} questions dans le périmètre) ===")
    print(
        f"hit@1 = {hit1 / n:.2f}   hit@3 = {hit3 / n:.2f}   MRR = {np.mean(reciprocal_ranks):.2f}"
    )
    if misses:
        print("\nQuestions où le bon document n'est pas en 1re position :")
        for question, expected, got in misses:
            print(f"  - {question}\n      attendu={expected}   obtenu={Path(got).stem}")

    print(f"\n=== Scores du meilleur passage ===")
    print(
        f"Dans le périmètre   : min {min(in_scope_top1):.2f}  10e pct {np.percentile(in_scope_top1, 10):.2f}  médiane {np.median(in_scope_top1):.2f}"
    )
    print(
        f"Hors périmètre ({len(out_scope_top1)}) : médiane {np.median(out_scope_top1):.2f}  90e pct {np.percentile(out_scope_top1, 90):.2f}  max {max(out_scope_top1):.2f}"
    )

    print(f"\n=== Choix du seuil de pertinence ===")
    print(
        f"{'seuil':>6} {'questions répondues':>20} {'hors périmètre rejetées':>25} {'score équilibré':>16}"
    )
    best_threshold, best_balance = 0.0, -1.0
    table = []
    for threshold in np.arange(0.05, 0.81, 0.05):
        answered = np.mean([score >= threshold for score in in_scope_top1])
        rejected = np.mean([score < threshold for score in out_scope_top1])
        balance = (answered + rejected) / 2
        table.append(
            {
                "threshold": round(float(threshold), 2),
                "answered": float(answered),
                "rejected": float(rejected),
                "balance": float(balance),
            }
        )
        print(f"{threshold:6.2f} {answered:20.2f} {rejected:25.2f} {balance:16.2f}")
        if balance > best_balance:
            best_threshold, best_balance = float(threshold), float(balance)

    print(
        f"\n→ Seuil conseillé : RAG_MIN_SCORE={best_threshold:.2f}  (score équilibré {best_balance:.2f})"
    )
    print(f"  Valeur actuelle du projet : {settings.effective_rag_min_score}")
    print("  Ajoute la valeur conseillée à backend/.env si elle diffère nettement.")

    REPORTS_DIR.mkdir(exist_ok=True)
    (REPORTS_DIR / f"rag_report_{args.mode}.json").write_text(
        json.dumps(
            {
                "mode": args.mode,
                "questions_in_scope": n,
                "hit_at_1": hit1 / n,
                "hit_at_3": hit3 / n,
                "mrr": float(np.mean(reciprocal_ranks)),
                "recommended_threshold": best_threshold,
                "table": table,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
