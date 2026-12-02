"""
Compare le moteur à règles et le modèle ML sur le jeu écrit à la main.

Usage (depuis backend, venv activé) :
    python -m ai_training.compare_engines
"""

import csv
from pathlib import Path

from sklearn.metrics import accuracy_score, f1_score

from app.ai.classifier import classify_text, classify_with_rules, get_classifier_info

HANDWRITTEN = Path(__file__).resolve().parent / "data" / "handwritten_test.csv"


def main() -> None:
    info = get_classifier_info()
    if info["engine"] != "ml":
        raise SystemExit(
            "Modèle ML absent : lance d'abord  python -m ai_training.train_classifier"
        )

    with HANDWRITTEN.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    texts = [row["text"] for row in rows]
    truth = [row["label"] for row in rows]

    rules_predictions = [classify_with_rules(text).category for text in texts]
    # classify_text applique aussi le seuil de confiance (comportement réel de l'application)
    ml_predictions = [classify_text(text).category for text in texts]

    print(f"Jeu écrit à la main : {len(texts)} réclamations\n")
    print(f"{'moteur':28} {'exactitude':>11} {'F1 macro':>9}")
    for name, predictions in (
        ("Règles à mots-clés (phase 03)", rules_predictions),
        (f"Modèle ML ({(info.get('model_name') or '?')[:20]}…)", ml_predictions),
    ):
        print(
            f"{name:28} {accuracy_score(truth, predictions):11.3f} {f1_score(truth, predictions, average='macro'):9.3f}"
        )

    print("\nExemples où les règles se trompent et le ML a raison :")
    shown = 0
    for text, expected, rule, ml in zip(
        texts, truth, rules_predictions, ml_predictions
    ):
        if rule != expected and ml == expected and shown < 5:
            print(f"  - {text}\n      vrai={expected}  règles={rule}  ML={ml}")
            shown += 1


if __name__ == "__main__":
    main()
