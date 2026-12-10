#!/bin/sh
# Démarrage du conteneur backend : migrations -> (optionnel) données de démonstration -> serveur.
set -e

echo "[entrypoint] Application des migrations Alembic..."
alembic upgrade head

if [ "${SEED_DEMO_DATA:-false}" = "true" ]; then
  echo "[entrypoint] Chargement des données de démonstration (sans effet si elles existent déjà)..."
  python -m app.db.seed
  python -m app.db.seed_tickets
  echo "[entrypoint] Chargement de la base de connaissances et construction de l'index..."
  python -m app.db.seed_kb --reindex
fi

echo "[entrypoint] Démarrage : $*"
exec "$@"
