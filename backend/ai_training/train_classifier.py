"""
Entraîne, compare, évalue et sauvegarde le classifieur de réclamations.

Usage (depuis backend, venv activé) :
    python -m ai_training.train_classifier

Produit :
    models_store/classifier.joblib        le modèle (ignoré par Git)
    models_store/classifier.meta.json     métadonnées (métriques, date, versions)
    ai_training/reports/classifier_report.json
    ../docs/screenshots/classifier_confusion_*.png
"""

import csv
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : on enregistre des images
import matplotlib.pyplot as plt
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    f1_score,
)
from sklearn.model_selection import StratifiedGroupKFold, cross_val_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

RANDOM_STATE = 42
CONFIDENCE_THRESHOLD = 0.45  # sous ce seuil : catégorie "other" (voir classifier.py)
REVIEW_THRESHOLD = 0.60  # sous ce seuil : badge « à vérifier » dans l'interface
PARSIMONY_MARGIN = 0.005

HERE = Path(__file__).resolve().parent
BACKEND_DIR = HERE.parent
DATA_DIR = HERE / "data"
REPORTS_DIR = HERE / "reports"
MODELS_DIR = BACKEND_DIR / "models_store"
SCREENSHOTS_DIR = BACKEND_DIR.parent / "docs" / "screenshots"


# ----------------------------------------------------------------------------
# Données
# ----------------------------------------------------------------------------
def load_csv(path: Path) -> tuple[list[str], list[str], list[str]]:
    """Retourne (textes, étiquettes, groupes). Le jeu écrit à la main n'a pas de colonne « group »."""
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    return (
        [row["text"] for row in rows],
        [row["label"] for row in rows],
        [row.get("group", "") for row in rows],
    )


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ----------------------------------------------------------------------------
# Candidats
# ----------------------------------------------------------------------------
def word_tfidf() -> TfidfVectorizer:
    return TfidfVectorizer(
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,
        lowercase=True,
        strip_accents="unicode",
    )


def char_tfidf() -> TfidfVectorizer:
    # "char_wb" : n-grammes de caractères à l'intérieur des mots -> robuste aux fautes de frappe
    return TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        sublinear_tf=True,
        min_df=2,
        lowercase=True,
        strip_accents="unicode",
    )


def word_char_features() -> FeatureUnion:
    return FeatureUnion([("word", word_tfidf()), ("char", char_tfidf())])


# (clé, nom lisible, fabrique) — du plus simple au plus riche
CANDIDATES = [
    (
        "word_nb",
        "TF-IDF mots + Naive Bayes",
        lambda: Pipeline([("tfidf", word_tfidf()), ("clf", MultinomialNB(alpha=0.1))]),
    ),
    (
        "word_lr",
        "TF-IDF mots + régression logistique",
        lambda: Pipeline(
            [
                ("tfidf", word_tfidf()),
                (
                    "clf",
                    LogisticRegression(max_iter=2000, C=10, class_weight="balanced"),
                ),
            ]
        ),
    ),
    (
        "wordchar_lr",
        "TF-IDF mots+caractères + régression logistique",
        lambda: Pipeline(
            [
                ("tfidf", word_char_features()),
                (
                    "clf",
                    LogisticRegression(max_iter=2000, C=10, class_weight="balanced"),
                ),
            ]
        ),
    ),
    (
        "wordchar_svm",
        "TF-IDF mots+caractères + SVM linéaire calibré",
        lambda: Pipeline(
            [
                ("tfidf", word_char_features()),
                ("clf", CalibratedClassifierCV(LinearSVC(C=1.0), cv=3)),
            ]
        ),
    ),
]


# ----------------------------------------------------------------------------
# Évaluation
# ----------------------------------------------------------------------------
def evaluate(model, texts: list[str], labels: list[str]) -> dict:
    predictions = model.predict(texts)
    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "f1_macro": float(f1_score(labels, predictions, average="macro")),
        "report": classification_report(
            labels, predictions, output_dict=True, zero_division=0
        ),
        "predictions": list(predictions),
    }


def selective_accuracy(model, texts: list[str], labels: list[str]) -> list[dict]:
    """
    Pour chaque seuil de confiance : quelle part des réclamations est classée automatiquement
    (couverture) et avec quelle exactitude ? C'est l'argument pour choisir le seuil.
    """
    probabilities = model.predict_proba(texts)
    classes = list(model.classes_)
    rows = []
    for threshold in (0.0, 0.30, 0.45, 0.60, 0.75, 0.90):
        kept = correct = 0
        for proba, truth in zip(probabilities, labels):
            if proba.max() >= threshold:
                kept += 1
                correct += int(classes[int(proba.argmax())] == truth)
        rows.append(
            {
                "threshold": threshold,
                "coverage": kept / len(labels),
                "accuracy_on_kept": (correct / kept) if kept else None,
            }
        )
    return rows


def save_confusion_matrix(
    labels_true, labels_pred, classes, title: str, path: Path
) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    ConfusionMatrixDisplay.from_predictions(
        labels_true,
        labels_pred,
        labels=classes,
        xticks_rotation=45,
        cmap="Oranges",
        ax=ax,
        colorbar=False,
    )
    ax.set_title(title)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def print_report(title: str, result: dict, classes: list[str]) -> None:
    print(f"\n=== {title} ===")
    print(
        f"Exactitude : {result['accuracy']:.3f}   F1 macro : {result['f1_macro']:.3f}"
    )
    print(f"{'catégorie':18} {'précision':>9} {'rappel':>8} {'F1':>7} {'effectif':>9}")
    for name in classes:
        r = result["report"][name]
        print(
            f"{name:18} {r['precision']:9.2f} {r['recall']:8.2f} {r['f1-score']:7.2f} {int(r['support']):9d}"
        )


# ----------------------------------------------------------------------------
# Programme principal
# ----------------------------------------------------------------------------
def main() -> None:
    dataset_path = DATA_DIR / "synthetic_dataset.csv"
    handwritten_path = DATA_DIR / "handwritten_test.csv"
    if not dataset_path.exists():
        raise SystemExit(
            "Jeu de données absent : lance d'abord  python -m ai_training.generate_dataset"
        )
    if not handwritten_path.exists():
        raise SystemExit(
            "Jeu écrit à la main absent : crée ai_training/data/handwritten_test.csv (étape 4)."
        )

    texts, labels, groups = load_csv(dataset_path)
    hand_texts, hand_labels, _ = load_csv(handwritten_path)
    classes = sorted(set(labels))
    print(
        f"Jeu synthétique : {len(texts)} exemples, {len(classes)} catégories, {len(set(groups))} scénarios."
    )
    print(
        f"Jeu écrit à la main : {len(hand_texts)} exemples (réservé à l'évaluation finale)."
    )

    # 1) Découpage PAR SCÉNARIO, AVANT tout le reste : un scénario du test n'apparaît JAMAIS dans
    #    l'entraînement. Un découpage au hasard serait trompeur : les gabarits se répètent, donc le
    #    test contiendrait des phrases quasi identiques à celles apprises (fuite de données).
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    train_idx, test_idx = next(splitter.split(texts, labels, groups))
    x_train = [texts[i] for i in train_idx]
    y_train = [labels[i] for i in train_idx]
    g_train = [groups[i] for i in train_idx]
    x_test = [texts[i] for i in test_idx]
    y_test = [labels[i] for i in test_idx]
    shared = {groups[i] for i in train_idx} & {groups[i] for i in test_idx}
    assert not shared, f"Fuite de données : scénarios communs {shared}"
    print(
        f"Entraînement : {len(x_train)} ({len(set(g_train))} scénarios)   "
        f"Test synthétique : {len(x_test)} ({len({groups[i] for i in test_idx})} scénarios, aucun commun)"
    )

    # 2) Validation croisée sur l'ENTRAÎNEMENT uniquement, elle aussi PAR SCÉNARIO
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    cv_scores: dict[str, float] = {}
    print(
        "\n=== Validation croisée par scénario (5 plis, F1 macro, sur l'entraînement) ==="
    )
    for key, name, factory in CANDIDATES:
        scores = cross_val_score(
            factory(), x_train, y_train, cv=cv, groups=g_train, scoring="f1_macro"
        )
        cv_scores[key] = float(scores.mean())
        print(f"{name:52} {scores.mean():.4f} (± {scores.std():.4f})")

    # 3) Choix par parcimonie : le plus simple dont le score est proche du meilleur
    best = max(cv_scores.values())
    chosen_key = next(
        key for key, _, _ in CANDIDATES if cv_scores[key] >= best - PARSIMONY_MARGIN
    )
    chosen_name, chosen_factory = next(
        (n, f) for k, n, f in CANDIDATES if k == chosen_key
    )
    print(
        f"\nModèle retenu : {chosen_name}  (règle de parcimonie, marge {PARSIMONY_MARGIN})"
    )

    # 4) Information seulement : tous les candidats sur le jeu écrit à la main
    #    (NE sert PAS à choisir le modèle, sinon ce jeu deviendrait un jeu de validation)
    print(
        "\n=== Information : candidats sur le jeu écrit à la main (non utilisé pour le choix) ==="
    )
    for key, name, factory in CANDIDATES:
        candidate = factory().fit(x_train, y_train)
        print(
            f"{name:52} F1 macro = {f1_score(hand_labels, candidate.predict(hand_texts), average='macro'):.3f}"
        )

    # 5) Entraînement final et évaluation
    model = chosen_factory().fit(x_train, y_train)
    synthetic = evaluate(model, x_test, y_test)
    handwritten = evaluate(model, hand_texts, hand_labels)
    print_report("Test synthétique (20 %)", synthetic, classes)
    print_report("Jeu écrit à la main", handwritten, classes)

    gap = synthetic["f1_macro"] - handwritten["f1_macro"]
    print(f"\nÉcart de F1 macro synthétique -> écrit à la main : {gap:+.3f}")
    print(
        "Un écart important est NORMAL : les données synthétiques sont plus régulières que la réalité."
    )

    selective = selective_accuracy(model, hand_texts, hand_labels)
    print("\n=== Seuil de confiance (jeu écrit à la main) ===")
    print(f"{'seuil':>6} {'couverture':>11} {'exactitude sur les cas classés':>32}")
    for row in selective:
        accuracy = (
            "—" if row["accuracy_on_kept"] is None else f"{row['accuracy_on_kept']:.2f}"
        )
        print(f"{row['threshold']:6.2f} {row['coverage']:11.2f} {accuracy:>32}")

    # 6) Sauvegardes
    MODELS_DIR.mkdir(exist_ok=True)
    model_path = MODELS_DIR / "classifier.joblib"
    joblib.dump(model, model_path)

    metadata = {
        "engine": "ml",
        "model_key": chosen_key,
        "model_name": chosen_name,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model_sha256": sha256_of(model_path),
        "labels": list(model.classes_),
        "confidence_threshold": CONFIDENCE_THRESHOLD,
        "review_threshold": REVIEW_THRESHOLD,
        "metrics": {
            "synthetic_test": {
                "accuracy": synthetic["accuracy"],
                "f1_macro": synthetic["f1_macro"],
            },
            "handwritten": {
                "accuracy": handwritten["accuracy"],
                "f1_macro": handwritten["f1_macro"],
            },
        },
        "cv_f1_macro": cv_scores,
        "data": {
            "synthetic_rows": len(texts),
            "synthetic_sha256": sha256_of(dataset_path),
            "handwritten_rows": len(hand_texts),
        },
        "versions": {
            "scikit_learn": sklearn.__version__,
            "python": platform.python_version(),
        },
        "disclaimer": "Entraîné sur des données SYNTHÉTIQUES ; performances réelles inconnues.",
    }
    (MODELS_DIR / "classifier.meta.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    REPORTS_DIR.mkdir(exist_ok=True)
    full_report = {
        **metadata,
        "reports": {
            "synthetic_test": synthetic["report"],
            "handwritten": handwritten["report"],
        },
        "selective_accuracy_handwritten": selective,
    }
    (REPORTS_DIR / "classifier_report.json").write_text(
        json.dumps(
            full_report,
            indent=2,
            ensure_ascii=False,
            default=lambda o: o.item() if hasattr(o, "item") else str(o),
        ),
        encoding="utf-8",
    )

    save_confusion_matrix(
        y_test,
        synthetic["predictions"],
        classes,
        "Matrice de confusion — test synthétique",
        SCREENSHOTS_DIR / "classifier_confusion_synthetic.png",
    )
    save_confusion_matrix(
        hand_labels,
        handwritten["predictions"],
        classes,
        "Matrice de confusion — jeu écrit à la main",
        SCREENSHOTS_DIR / "classifier_confusion_handwritten.png",
    )

    print(f"\nModèle enregistré : {model_path}")
    print(f"Rapport : {REPORTS_DIR / 'classifier_report.json'}")
    print(f"Images : {SCREENSHOTS_DIR}")


if __name__ == "__main__":
    main()
