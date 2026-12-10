# =============================================================================
# SmartConnect : image du backend (FastAPI)
#   builder : installe les dépendances, télécharge le modèle d'embeddings, entraîne le classifieur
#   runtime : image finale légère, utilisateur NON root  (cible par défaut de docker compose)
#   test    : runtime + pytest  (docker build --target test)
# =============================================================================

# ---------- Étape 1 : construction ----------
FROM python:3.14-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUTF8=1 \
    HF_HOME=/opt/hf-cache \
    ANONYMIZED_TELEMETRY=False

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app/backend

# 1) PyTorch version CPU : évite ~2 Go de bibliothèques CUDA inutiles (pas de GPU dans le conteneur)
RUN pip install torch==2.15.0 \
    --index-url https://download.pytorch.org/whl/cpu \
    --extra-index-url https://pypi.org/simple

# 2) Dépendances (couche mise en cache tant que requirements.txt ne change pas)
COPY requirements.txt ./
RUN pip install -r requirements.txt

# 3) Modèle d'embeddings téléchargé UNE FOIS, à la construction : le conteneur démarre sans Internet
ARG EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
RUN python -c "import os; from sentence_transformers import SentenceTransformer; SentenceTransformer(os.environ['EMBEDDING_MODEL'])"

# 4) Code source, puis entraînement du classifieur (classifier.joblib est ignoré par git : on le génère ici)
COPY . .
RUN mkdir -p /app/docs/screenshots \
    && python -m ai_training.train_classifier


# ---------- Étape 2 : image finale ----------
FROM python:3.14-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    PATH="/opt/venv/bin:$PATH" \
    HF_HOME=/opt/hf-cache \
    HF_HUB_OFFLINE=1 \
    ANONYMIZED_TELEMETRY=False

# Utilisateur système sans privilèges
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /app --shell /usr/sbin/nologin app

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /opt/hf-cache /opt/hf-cache

WORKDIR /app/backend
COPY --from=builder --chown=app:app /app/backend /app/backend

# Dossier des données persistantes (index Chroma) : sera monté comme volume Docker.
# sed : retire d'éventuels retours à la ligne Windows (CRLF) qui casseraient le script.
RUN mkdir -p /app/backend/data \
    && chown -R app:app /app/backend/data \
    && sed -i 's/\r$//' docker-entrypoint.sh \
    && chmod +x docker-entrypoint.sh

USER app
EXPOSE 8000

ENTRYPOINT ["./docker-entrypoint.sh"]
# UN seul processus : la limitation de débit est en mémoire (voir app/core/rate_limit.py)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]


# ---------- Étape 3 (optionnelle) : tests ----------
FROM runtime AS test
USER root
RUN pip install pytest
USER app
ENTRYPOINT []
CMD ["python", "-m", "pytest"]
