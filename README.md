<div align="center">

# 📡 SmartConnect

### Plateforme de relation client pour opérateur télécom, avec **classification IA des réclamations** et **chatbot RAG**

![React](https://img.shields.io/badge/React_19-TypeScript-61DAFB?logo=react&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python_3.14-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-4169E1?logo=postgresql&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG-FF6F61)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

**[🎬 Voir la démo vidéo (5 min)](https://drive.google.com/file/d/1vuo4mmS2ahi8Z-hR3EWREsGyMeqHvPvV/view?usp=sharing)** · **[📄 Cahier des charges](docs/conception/cahier_des_charges.md)** · **[📐 Diagrammes](docs/conception/diagrammes.md)**

![Aperçu SmartConnect](docs/screenshots/02_client_dashboard.png)

</div>

> **🇬🇧 TL;DR** — Full-stack telecom customer-support platform (React + FastAPI + PostgreSQL). Customer tickets are **auto-classified by an ML model (96.6 % accuracy)**, a **RAG chatbot** answers from a knowledge base with hallucination guardrails, and the whole stack runs with **one command** (`docker compose up`). Security-first: refresh-token rotation, rate limiting, role-based access verified by an automated permission matrix, least-privilege DB role, hardened containers.

---

## 🎯 Le problème

Les opérateurs reçoivent chaque jour des milliers de demandes (factures, réseau, SIM, forfaits). Le tri est manuel, les questions sont répétitives et le client ne sait jamais où en est sa demande.

| Problème | Réponse de SmartConnect |
|---|---|
| Tri manuel des réclamations | **Classification automatique** par machine learning + priorité calculée |
| Questions répétitives | **Chatbot RAG** appuyé sur une base de connaissances |
| Suivi opaque | **Tickets** avec historique complet des statuts |
| Aucune vision globale | **Dashboard admin** avec statistiques |
| Informations dispersées | **Espace client unifié** (forfaits, consommation, factures) |

---

## ⭐ Points forts

### 🤖 IA appliquée et mesurée (pas juste « branchée »)
- **Classifieur de réclamations** : TF-IDF mots + caractères → SVM linéaire calibré, **7 catégories**. Quatre modèles comparés en validation croisée, le meilleur est retenu automatiquement.
- **Évalué sur 2 jeux** : **96,6 %** d'accuracy sur données synthétiques et **83,9 %** sur 56 réclamations **écrites à la main** (le chiffre honnête, hors du jeu d'entraînement).
- **Human-in-the-loop** : sous 60 % de confiance, l'interface affiche « à vérifier » ; l'agent peut **corriger la catégorie**.
- **Repli automatique** : si le modèle est absent ou corrompu, un moteur à règles prend le relais (l'application ne tombe jamais). Intégrité du modèle vérifiée par **SHA-256**.
- **Chatbot RAG** : embeddings multilingues (MiniLM) + ChromaDB, **Hit@1 = 79 %, Hit@3 = 83 %, MRR = 0,82** sur 29 questions, avec **seuil de rejet calibré** (0,25).
- **Garde-fous anti-hallucination** : le prompt interdit d'inventer prix, délais ou numéros ; réponse de repli si le contexte est insuffisant ; les messages utilisateur sont traités comme **données et non comme instructions** (résistance au prompt injection).
- **LLM local** (Ollama) optionnel : **aucune donnée client ne quitte la machine**. Sans LLM, un mode *extractif* fonctionne quand même.
- Pipeline reproductible : génération du dataset, entraînement, comparaison de moteurs, évaluation RAG (`backend/ai_training/`).

### 🛡️ Sécurité traitée sérieusement
| Mesure | Détail |
|---|---|
| Sessions | Access token JWT court + **refresh token en cookie HttpOnly**, **rotation** et **révocation** en base (déconnexion, changement de mot de passe, vol détecté) |
| Mots de passe | **bcrypt** avec coût configurable, mise à niveau automatique des anciens hash, refus des mots de passe courants ou liés à l'identité |
| Anti brute-force | Blocage après échecs de connexion + **rate limiting à fenêtre glissante** (global par IP, par utilisateur pour le chat et les tickets) |
| Autorisations | **Test automatique de la matrice de permissions** : toutes les routes × 4 profils (anonyme, client, agent, admin). Une route absente de la matrice **fait échouer le test** (« sûr par défaut ») |
| En-têtes HTTP | CSP stricte, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`, HSTS en production |
| Base de données | Rôle applicatif **à moindre privilège** (pas de DROP/ALTER/TRUNCATE) : [`db_least_privilege.sql`](docs/securite/db_least_privilege.sql) |
| Conteneurs | Utilisateur **non-root**, `cap_drop: ALL`, `no-new-privileges`, aucun port exposé hors nginx |
| Journalisation | Événements de sécurité structurés, e-mails **pseudonymisés** dans les logs |

### 🧱 Ingénierie propre
- **Architecture en couches** : routers → services → modèles → schémas (Pydantic), erreurs centralisées.
- **48 endpoints REST** versionnés (`/api/v1`), documentés automatiquement (Swagger).
- **Migrations Alembic**, pagination générique, séparation stricte des rôles.
- **Contrat API typé de bout en bout** : les types TypeScript sont **générés depuis l'OpenAPI** du backend (`npm run gen:api`).
- Frontend : routes protégées par rôle, **lazy loading** des pages lourdes (Recharts), `ErrorBoundary`, composants UI réutilisables, détection hors-ligne.
- **Dockerfile multi-étapes** : modèle d'embeddings téléchargé **au build** (démarrage sans Internet), PyTorch **CPU only** (≈ 2 Go économisés), classifieur entraîné pendant le build, cible `test` dédiée.
- **Un seul `docker compose up --build`** : base, migrations, données de démo, index de recherche et application.

---

## 🖼️ Aperçu de l'application

### Connexion
![Connexion](docs/screenshots/01_login.png)

### 👤 Espace client
| Tableau de bord | Forfaits |
|---|---|
| ![Dashboard client](docs/screenshots/02_client_dashboard.png) | ![Forfaits](docs/screenshots/03_client_plans.png) |

| Consommation | Factures |
|---|---|
| ![Consommation](docs/screenshots/04_client_usage.png) | ![Factures](docs/screenshots/05_client_invoices.png) |

### 🎫 Réclamation avec catégorie suggérée par l'IA
| Nouvelle réclamation | Détail et historique |
|---|---|
| ![Nouveau ticket](docs/screenshots/06_ticket_new.png) | ![Détail ticket](docs/screenshots/07_ticket_detail.png) |

### 💬 Assistant IA (RAG)
![Chatbot](docs/screenshots/08_chatbot.png)

### 🎧 Espace agent
| Tableau de bord | Liste des tickets |
|---|---|
| ![Dashboard agent](docs/screenshots/09_agent_dashboard.png) | ![Tickets](docs/screenshots/10_agent_tickets.png) |

### 🛠️ Espace administrateur
| Statistiques | Utilisateurs |
|---|---|
| ![Statistiques](docs/screenshots/11_admin_stats.png) | ![Utilisateurs](docs/screenshots/12_admin_users.png) |

| Forfaits | Base de connaissances |
|---|---|
| ![Forfaits](docs/screenshots/13_admin_plans.png) | ![Base de connaissances](docs/screenshots/14_admin_knowledge.png) |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U([Navigateur]) --> N[nginx<br/>SPA React + proxy /api]
    N --> B[Backend FastAPI]
    B --> DB[(PostgreSQL 16)]
    B --> C[Classifieur<br/>scikit-learn]
    B --> R[RAG<br/>MiniLM + ChromaDB]
    R -.optionnel.-> O[Ollama<br/>LLM local]
```

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant ML as Classifieur
    participant DB as PostgreSQL
    C->>API: POST /tickets (texte libre)
    API->>ML: classify(texte)
    ML-->>API: catégorie + confiance
    API->>API: priorité (règles : urgent / élevée / moyenne / basse)
    API->>DB: INSERT ticket + historique
    API-->>C: ticket (catégorie, priorité, « à vérifier » si confiance < 60 %)
```

| Couche | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, React Router 7, Recharts, Axios |
| Backend | FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, PyJWT, bcrypt |
| Données | PostgreSQL 16 |
| IA | scikit-learn, sentence-transformers, ChromaDB, Ollama |
| DevOps | Docker multi-étapes, Docker Compose, nginx, healthchecks |

---

## 🚀 Démarrage rapide

**Prérequis :** [Docker Desktop](https://www.docker.com/products/docker-desktop/)

```bash
git clone https://github.com/<votre-compte>/smartconnect.git
cd smartconnect
cp .env.example .env            # Windows : copy .env.example .env

# Générer les 2 secrets obligatoires et les coller dans .env
python -c "import secrets; print(secrets.token_hex(16))"       # POSTGRES_PASSWORD
python -c "import secrets; print(secrets.token_urlsafe(64))"   # SECRET_KEY

docker compose up --build
```

Premier démarrage : quelques minutes (migrations, données de démo, index de recherche).

| Service | URL |
|---|---|
| Application | http://localhost:8080 |
| API (Swagger) | http://localhost:8080/docs |

### 🔑 Comptes de démonstration
| Rôle | Email | Mot de passe |
|---|---|---|
| Admin | `admin@smartconnect.test` | `Admin12345` |
| Agent | `agent1@smartconnect.test` (→ `agent3`) | `Demo12345` |
| Client | `client1@smartconnect.test` (`client2`, …) | `Demo12345` |

> Données **fictives** et comptes de démonstration uniquement.

### 🧠 Activer un vrai LLM local (optionnel)
```bash
# dans .env : LLM_MODE=ollama
docker compose --profile llm up -d
docker compose exec ollama ollama pull qwen2.5:3b
```

---

## 🧪 Qualité et tests

| Niveau | Outil | Contenu |
|---|---|---|
| Unitaires | `pytest` (30 tests) | Sécurité (JWT, hash, politique de mot de passe), rate limiting, configuration, IA |
| Intégration | `scripts/smoke_test.py` | Parcours complet de l'API |
| Autorisations | `scripts/authz_matrix_test.py` | **Toutes les routes × anonyme / client / agent / admin** |
| Environnement | `scripts/check_environment.py` | Vérifie la configuration avant lancement |
| Frontend | `tsc -b` + ESLint | Typage strict, règles React Hooks |

```bash
cd backend && pip install -r requirements.txt -r requirements-dev.txt && pytest
```

---

## 📊 Résultats IA

| Modèle de classification (CV F1 macro) | Score |
|---|---|
| TF-IDF mots + Naive Bayes | 0,667 |
| TF-IDF mots + Régression logistique | 0,723 |
| TF-IDF mots+caractères + Régression logistique | 0,818 |
| **TF-IDF mots+caractères + SVM calibré** ✅ | **0,828** |

| Jeu de test | Accuracy | F1 macro |
|---|---|---|
| Synthétique (2 100 lignes) | 96,6 % | 96,4 % |
| **Manuscrit (56 lignes, hors entraînement)** | **83,9 %** | **83,8 %** |

| Matrice de confusion : synthétique | Matrice de confusion : manuscrit |
|---|---|
| ![Synthétique](docs/screenshots/classifier_confusion_synthetic.png) | ![Manuscrit](docs/screenshots/classifier_confusion_handwritten.png) |

---

## 🧭 Choix de conception 

| Choix | Raison |
|---|---|
| Classifieur classique (SVM) plutôt qu'un LLM | Rapide, explicable, léger, mesurable, fonctionne hors ligne |
| Données synthétiques **+** jeu manuscrit | Le synthétique gonfle les scores ; le jeu manuscrit donne la vraie performance |
| Cookie HttpOnly pour le refresh token | Inaccessible au JavaScript, donc résistant au vol par XSS |
| LLM local | Confidentialité des données clients |


---

## 📁 Structure du dépôt

```
smartconnect/
├── backend/
│   ├── app/            # routers · services · models · schemas · core · ai
│   ├── ai_training/    # dataset, entraînement, évaluation (reproductible)
│   ├── knowledge_base/ # 20 fiches utilisées par le chatbot
│   ├── alembic/        # migrations
│   ├── scripts/        # smoke test, matrice d'autorisations
│   └── tests/
├── frontend/           # React + TypeScript
├── docs/               # conception, sécurité, screenshots
└── docker-compose.yml
```

## 🔗 Documentation complète
[Cahier des charges](docs/conception/cahier_des_charges.md) · [Diagrammes UML](docs/conception/diagrammes.md) · [Schéma SQL](docs/conception/schema_reference.sql) · [Sécurité BD](docs/securite/db_least_privilege.sql)

---

<div align="center">

**👤 Auteur : _Chaimaa El Affas_** · [LinkedIn](https://www.linkedin.com/in/chaimaa-el-affas-b793312b1/) · [Email](chaimaa.elaffas1@gmail.com)

*Projet pédagogique : toutes les données sont fictives.*

</div>
