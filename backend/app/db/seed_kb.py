"""
Charge les documents de backend/knowledge_base/*.md dans la table kb_documents.

Usage (depuis backend, venv activé) :
    python -m app.db.seed_kb                  # ajoute les documents manquants (par titre)
    python -m app.db.seed_kb --reindex        # puis construit l'index de recherche
    python -m app.db.seed_kb --replace --reindex   # SUPPRIME d'abord tous les documents de la base
"""

import argparse

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.kb_files import load_kb_files
from app.db.session import SessionLocal
from app.models import KbDocument
from app.services import kb_service


def seed(db: Session, replace: bool) -> tuple[int, int]:
    files = load_kb_files()
    if not files:
        raise SystemExit(
            "Aucun fichier dans knowledge_base/ : lance  python -m ai_training.write_knowledge_base"
        )
    if replace:
        db.execute(delete(KbDocument))
        db.flush()

    existing = {title.lower() for title in db.scalars(select(KbDocument.title)).all()}
    created = 0
    for file in files:
        if file.title.lower() in existing:
            continue
        db.add(KbDocument(title=file.title, content=file.content, source=file.source))
        created += 1
    db.commit()
    return created, len(files)


def main() -> None:
    parser = argparse.ArgumentParser(description="Charge la base de connaissances.")
    parser.add_argument(
        "--replace", action="store_true", help="Supprime les documents existants avant."
    )
    parser.add_argument(
        "--reindex", action="store_true", help="Construit l'index de recherche ensuite."
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        created, total = seed(db, args.replace)
        print(f"{created} document(s) ajouté(s) ({total} fichiers lus).")
        if args.reindex:
            print(
                "Construction de l'index… (la première fois, le modèle d'embeddings est téléchargé)"
            )
            stats = kb_service.reindex(db)
            print(
                f"Index prêt : {stats['documents']} documents, {stats['chunks']} morceaux, "
                f"mode {stats['mode']}, {stats['duration_ms']} ms."
            )


if __name__ == "__main__":
    main()
