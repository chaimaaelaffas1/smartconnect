# Cahier des charges — SmartConnect

## 1. Identité du projet

| Champ | Valeur |
|---|---|
| Nom | **SmartConnect** |
| Type | Application web Full-Stack (SPA React + API REST FastAPI) |
| Domaine | Télécommunications — relation client |


## 2. Contexte et problématique

Les opérateurs de télécommunications reçoivent chaque jour de nombreuses demandes : questions sur la facture, problèmes de réseau, activation de SIM, changement de forfait. Leur traitement manuel est lent (tri à la main), coûteux (questions répétitives) et peu traçable (le client ignore où en est sa demande).

**Problématique :** comment concevoir une plateforme web qui permet au client de suivre ses services et ses réclamations, tout en automatisant le tri des réclamations et en offrant une assistance instantanée via un chatbot, afin de réduire la charge des agents et d'accélérer le traitement ?

**Solution proposée :**

| Problème | Réponse de SmartConnect |
|---|---|
| Tri manuel des réclamations | Classification automatique par un modèle de machine learning |
| Questions répétitives | Chatbot RAG basé sur une base de connaissances |
| Suivi opaque | Système de tickets avec historique des statuts |
| Pas de vision globale pour la direction | Dashboard d'administration avec statistiques |
| Informations dispersées | Espace client unifié (forfaits, consommation, factures) |

**Hypothèses et limites :** données fictives ou synthétiques, aucune connexion à un système d'opérateur réel, aucun paiement réel, chatbot limité par la qualité de la base de connaissances et la taille du modèle local.

## 3. Périmètre

### Inclus
- Authentification JWT avec trois rôles (client, agent, admin)
- Espace client (profil, forfaits, consommation et factures simulées)
- Gestion complète des tickets
- Classification IA des réclamations
- Chatbot RAG avec LLM local
- Espace admin et statistiques
- Tests, Docker, documentation, démonstration

### Exclu
- Paiement en ligne réel
- Intégration à un vrai système d'opérateur (CRM, facturation, réseau)
- Envoi d'e-mails / SMS réels
- Application mobile native
- Support multilingue complet (interface et classifieur en français uniquement)
- Haute disponibilité et montée en charge de production

## 4. Acteurs

| Acteur | Rôle |
|---|---|
| Visiteur | Personne non connectée : s'inscrit ou se connecte |
| Client | Utilisateur final authentifié : consulte ses services, fait des réclamations, utilise le chatbot |
| Agent | Employé du support : traite les tickets |
| Administrateur | Supervise la plateforme, gère les utilisateurs, consulte les statistiques (hérite des droits de l'agent) |
| Module IA de classification | Système interne (scikit-learn) : classe les réclamations |
| Chatbot RAG | Système interne (embeddings + ChromaDB + Ollama) : répond aux questions |

Un client n'a de droits que sur ses propres données.

## 5. Besoins fonctionnels

Priorité : **M** = indispensable, **S** = important, **C** = bonus.

### Authentification (AUTH)

| ID | Besoin | Acteur | Priorité |
|---|---|---|---|
| FR-AUTH-01 | S'inscrire avec e-mail, mot de passe, nom complet, téléphone (rôle `client` par défaut) | Visiteur | M |
| FR-AUTH-02 | Se connecter et recevoir un JWT | Tous | M |
| FR-AUTH-03 | Obtenir un nouveau jeton d'accès via un jeton de rafraîchissement | Tous | S |
| FR-AUTH-04 | Consulter son profil (`/me`) | Tous | M |
| FR-AUTH-05 | Modifier son profil et son mot de passe | Client, Agent, Admin | M |
| FR-AUTH-06 | Accès aux routes selon le rôle (403 si interdit) | Système | M |
| FR-AUTH-07 | Désactiver / réactiver un compte | Admin | S |

### Espace client (CLI)

| ID | Besoin | Acteur | Priorité |
|---|---|---|---|
| FR-CLI-01 | Voir la liste des forfaits disponibles | Client | M |
| FR-CLI-02 | Voir ses abonnements actifs | Client | M |
| FR-CLI-03 | Voir sa consommation du mois (data, minutes, SMS), simulée | Client | M |
| FR-CLI-04 | Voir l'historique de consommation (graphique) | Client | S |
| FR-CLI-05 | Voir et filtrer ses factures | Client | M |
| FR-CLI-06 | Télécharger une facture au format PDF | Client | C |

### Tickets (TCK)

| ID | Besoin | Acteur | Priorité |
|---|---|---|---|
| FR-TCK-01 | Créer une réclamation (sujet, description) | Client | M |
| FR-TCK-02 | Classer automatiquement la réclamation (catégorie + confiance) | Système IA | M |
| FR-TCK-03 | Attribuer une priorité initiale par règles de mots-clés | Système | S |
| FR-TCK-04 | Lister ses tickets avec filtres et pagination | Client | M |
| FR-TCK-05 | Voir le détail d'un ticket et la conversation | Client, Agent, Admin | M |
| FR-TCK-06 | Ajouter un message à un ticket | Client, Agent, Admin | M |
| FR-TCK-07 | Ajouter une note interne (invisible du client) | Agent, Admin | S |
| FR-TCK-08 | Lister tous les tickets avec filtres | Agent, Admin | M |
| FR-TCK-09 | Assigner un ticket à un agent | Admin (agent : prise en charge) | M |
| FR-TCK-10 | Changer le statut selon les transitions autorisées | Agent, Admin | M |
| FR-TCK-11 | Corriger manuellement la catégorie proposée par l'IA | Agent, Admin | S |
| FR-TCK-12 | Consulter l'historique des changements de statut | Agent, Admin (client : lecture simple) | M |
| FR-TCK-13 | Clôturer ou rouvrir son ticket résolu | Client | S |

### Administration (ADM)

| ID | Besoin | Acteur | Priorité |
|---|---|---|---|
| FR-ADM-01 | Lister, créer, modifier, désactiver des clients | Admin | M |
| FR-ADM-02 | Lister, créer, modifier, désactiver des agents | Admin | M |
| FR-ADM-03 | Gérer les forfaits (CRUD) | Admin | M |
| FR-ADM-04 | Associer un forfait à un client (abonnement) | Admin | M |
| FR-ADM-05 | Voir des statistiques (tickets par statut, catégorie, jour ; temps moyen de résolution ; charge par agent) | Admin | M |
| FR-ADM-06 | Voir la précision de l'IA (catégories corrigées / total) | Admin | C |
| FR-ADM-07 | Gérer les documents de la base de connaissances | Admin | S |

### Intelligence artificielle (IA)

| ID | Besoin | Acteur | Priorité |
|---|---|---|---|
| FR-IA-01 | Endpoint de classification d'un texte | Système | M |
| FR-IA-02 | Chatbot : poser une question, obtenir une réponse avec sources | Client | M |
| FR-IA-03 | Historique des conversations du chatbot | Client | S |
| FR-IA-04 | Répondre « je ne sais pas » si aucune source pertinente | Système | M |
| FR-IA-05 | Proposer « Créer une réclamation » quand le chatbot ne peut pas aider | Client | C |

### Dashboard (DSH)

| ID | Besoin | Acteur | Priorité |
|---|---|---|---|
| FR-DSH-01 | Dashboard client : forfait, consommation, factures, tickets récents | Client | M |
| FR-DSH-02 | Dashboard agent : mes tickets ouverts, tickets non assignés | Agent | S |
| FR-DSH-03 | Dashboard admin : KPI et graphiques interactifs | Admin | M |
| FR-DSH-04 | Interface responsive (mobile, tablette, desktop) | Tous | M |

## 6. Besoins non fonctionnels

| ID | Catégorie | Exigence | Vérification |
|---|---|---|---|
| NFR-01 | Sécurité | Mots de passe hachés (jamais en clair) | Inspection de la base |
| NFR-02 | Sécurité | Toutes les routes privées exigent un JWT valide | Tests Pytest |
| NFR-03 | Sécurité | Un client n'accède qu'à ses propres données | Tests Pytest (client A → ticket du client B = 403/404) |
| NFR-04 | Sécurité | Validation de toutes les entrées côté serveur | Tests, Swagger |
| NFR-05 | Performance | Réponse API < 500 ms (routes non-IA, en local) | Mesure manuelle |
| NFR-06 | Performance | Classification < 1 s ; réponse chatbot < 30 s sur 8 GB RAM (plan B extractif < 3 s) | Mesure manuelle |
| NFR-07 | Maintenabilité | Architecture en couches (routers / services / models / schemas) | Revue de code |
| NFR-08 | Maintenabilité | Couverture de tests ≥ 60 % sur le back-end | `pytest --cov` |
| NFR-09 | Portabilité | Lancement local documenté ; Docker fourni | README |
| NFR-10 | Utilisabilité | Interface en français, responsive, messages d'erreur clairs | Test sur mobile (DevTools) |
| NFR-11 | Coût | Budget 0 DH | Tableau de conformité |
| NFR-12 | Traçabilité | Historique des statuts de tickets | Table `ticket_status_history` |
| NFR-13 | Documentation | API documentée automatiquement (OpenAPI) | `/docs` |
| NFR-14 | Transparence | Données simulées signalées en base et dans l'interface | Badge « Données simulées » |

## 7. Contraintes

| Type | Contrainte |
|---|---|
| Technique | React, TypeScript, Tailwind, Python, FastAPI, PostgreSQL, SQLAlchemy, JWT, scikit-learn, Pytest, Docker, Git |
| Matériel | Windows 11, 8 GB RAM, i5 / Ryzen 5 |
| Financière | 0 DH, aucune API payante, aucune carte bancaire |
| Données | Synthétiques ou publiques uniquement |

## 8. Livrables

1. Code source sur GitHub (front, back, IA, Docker)
2. Documentation : README, documentation technique, diagrammes
3. Modèle IA entraîné + rapport d'évaluation
4. Jeu de données de démonstration (script de seed)

## 9. Critères d'acceptation

1. Un client peut s'inscrire, se connecter, voir ses forfaits, sa consommation et ses factures.
2. Un client peut créer une réclamation et la voir classée automatiquement.
3. Un agent peut traiter un ticket jusqu'à sa résolution.
4. Un admin voit un dashboard avec des statistiques cohérentes.
5. Le chatbot répond avec des sources, ou dit qu'il ne sait pas.
6. Aucune donnée d'un client n'est accessible par un autre client.
7. Les tests Pytest passent.
8. Le projet démarre en local en suivant uniquement le README.
