# Diagrammes — SmartConnect

## 1. Diagramme de cas d'utilisation

```mermaid
flowchart LR
    V([Visiteur])
    C([Client])
    A([Agent])
    AD([Administrateur])

    subgraph SmartConnect
        UC1(S'inscrire)
        UC2(Se connecter)
        UC3(Gérer son profil)
        UC4(Consulter forfaits)
        UC5(Consulter consommation)
        UC6(Consulter factures)
        UC7(Créer une réclamation)
        UC8(Suivre ses réclamations)
        UC9(Discuter avec le chatbot)
        UC10(Traiter les tickets)
        UC11(Changer le statut)
        UC12(Corriger la catégorie IA)
        UC13(Gérer clients et agents)
        UC14(Gérer les forfaits)
        UC15(Consulter les statistiques)
        UC16(Gérer la base de connaissances)
    end

    V --> UC1
    V --> UC2
    C --> UC2
    C --> UC3
    C --> UC4
    C --> UC5
    C --> UC6
    C --> UC7
    C --> UC8
    C --> UC9
    A --> UC10
    A --> UC11
    A --> UC12
    AD --> UC13
    AD --> UC14
    AD --> UC15
    AD --> UC16
    AD -. hérite des droits de .-> A
```

## 2. Diagramme de classes (modèle du domaine)

```mermaid
classDiagram
    class User {
        +int id
        +str email
        +str hashed_password
        +str full_name
        +str phone
        +str role
        +bool is_active
        +datetime created_at
    }
    class Plan {
        +int id
        +str name
        +str description
        +decimal monthly_price_mad
        +decimal data_gb
        +int voice_minutes
        +int sms_count
        +bool is_active
    }
    class Subscription {
        +int id
        +str phone_number
        +str status
        +date start_date
        +date end_date
    }
    class UsageRecord {
        +int id
        +date period_month
        +decimal data_used_gb
        +int voice_used_minutes
        +int sms_used
        +bool is_simulated
    }
    class Invoice {
        +int id
        +str invoice_number
        +date period_month
        +decimal amount_mad
        +str status
        +date due_date
        +datetime paid_at
    }
    class Ticket {
        +int id
        +str reference
        +str subject
        +str description
        +str category
        +str category_source
        +float ai_confidence
        +str priority
        +str status
        +datetime created_at
        +datetime resolved_at
    }
    class TicketMessage {
        +int id
        +str content
        +bool is_internal
        +datetime created_at
    }
    class TicketStatusHistory {
        +int id
        +str old_status
        +str new_status
        +datetime changed_at
    }
    class KbDocument {
        +int id
        +str title
        +str content
        +str source
    }
    class ChatSession {
        +int id
        +datetime created_at
    }
    class ChatMessage {
        +int id
        +str role
        +str content
        +json sources
        +datetime created_at
    }

    User "1" --> "0..*" Subscription : possède
    Plan "1" --> "0..*" Subscription : concerne
    Subscription "1" --> "0..*" UsageRecord : génère
    Subscription "1" --> "0..*" Invoice : facturée par
    User "1" --> "0..*" Ticket : crée (customer)
    User "0..1" --> "0..*" Ticket : traite (agent)
    Ticket "1" --> "0..*" TicketMessage : contient
    Ticket "1" --> "0..*" TicketStatusHistory : historise
    User "1" --> "0..*" TicketMessage : écrit
    User "1" --> "0..*" ChatSession : ouvre
    ChatSession "1" --> "0..*" ChatMessage : contient
```

## 3. Diagramme de séquence : connexion (JWT)

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant F as Front-End React
    participant A as API FastAPI
    participant D as PostgreSQL

    U->>F: Saisit e-mail + mot de passe
    F->>A: POST /api/v1/auth/login
    A->>D: SELECT user WHERE email = ?
    D-->>A: user (hashed_password, role, is_active)
    A->>A: Vérifie le mot de passe (hash)
    alt identifiants valides
        A->>A: Génère access_token + refresh_token (JWT signés)
        A-->>F: 200 {access_token, refresh_token, token_type}
        F->>F: Stocke les jetons
        F-->>U: Redirige vers le dashboard selon le rôle
    else identifiants invalides
        A-->>F: 401 {"detail": "Identifiants incorrects"}
        F-->>U: Affiche l'erreur
    end
```

## 4. Diagramme de séquence : création d'une réclamation avec classification IA

```mermaid
sequenceDiagram
    actor C as Client
    participant F as Front-End
    participant A as API
    participant S as TicketService
    participant AI as ClassifierService
    participant D as PostgreSQL

    C->>F: Soumet sujet + description
    F->>A: POST /api/v1/tickets (Bearer JWT)
    A->>A: Valide JWT + rôle client + schéma Pydantic
    A->>S: create_ticket(user, data)
    S->>AI: predict(sujet + description)
    AI-->>S: (category, confidence)
    S->>S: Calcule la priorité (règles mots-clés)
    S->>D: INSERT ticket + status_history (open)
    D-->>S: ticket
    S-->>A: ticket
    A-->>F: 201 Created
    F-->>C: Confirmation + catégorie suggérée
```

## 5. Diagramme de séquence : chatbot RAG

```mermaid
sequenceDiagram
    actor C as Client
    participant F as Front-End
    participant A as API
    participant R as RAGService
    participant V as ChromaDB
    participant L as Ollama (LLM)
    participant D as PostgreSQL

    C->>F: Pose une question
    F->>A: POST /api/v1/chat (Bearer JWT)
    A->>R: answer(question)
    R->>R: Calcule l'embedding de la question
    R->>V: Recherche des k passages les plus proches
    V-->>R: passages + scores
    alt au moins un passage pertinent
        R->>L: Prompt = consignes + passages + question
        L-->>R: Réponse générée
        R-->>A: réponse + sources
    else aucun passage pertinent
        R-->>A: "Je n'ai pas trouvé l'information" + suggestion de ticket
    end
    A->>D: Enregistre le message (chat_messages)
    A-->>F: 200 {answer, sources}
    F-->>C: Affiche la réponse et ses sources
```

## 6. Diagramme d'états : cycle de vie d'un ticket

```mermaid
stateDiagram-v2
    [*] --> open : création par le client
    open --> in_progress : agent prend en charge
    in_progress --> waiting_customer : agent demande une info
    waiting_customer --> in_progress : client répond
    in_progress --> resolved : agent résout
    resolved --> closed : client confirme / délai écoulé
    resolved --> in_progress : client rouvre
    closed --> [*]
```

**Transitions autorisées :**

| De \ Vers | `open` | `in_progress` | `waiting_customer` | `resolved` | `closed` |
|---|---|---|---|---|---|
| `open` | — | ✅ agent/admin | ❌ | ❌ | ❌ |
| `in_progress` | ❌ | — | ✅ agent/admin | ✅ agent/admin | ❌ |
| `waiting_customer` | ❌ | ✅ client/agent/admin | ❌ | ❌ | ❌ |
| `resolved` | ❌ | ✅ client (rouvrir) / agent | ❌ | — | ✅ client/agent/admin |
| `closed` | ❌ | ❌ | ❌ | ❌ | — |

## 7. Diagramme d'architecture logique (déploiement local)

```mermaid
flowchart TB
    subgraph PC_Etudiante["PC Windows 11 (8 GB RAM)"]
        direction TB
        B[Navigateur<br/>React SPA]
        subgraph Backend_Process["Processus Python (Uvicorn)"]
            R[Routers]
            SV[Services]
            M[Models SQLAlchemy]
            AIM[Modules IA]
        end
        PG[(PostgreSQL)]
        CH[(ChromaDB<br/>dossier backend/data/chroma)]
        JB[[classifier.joblib]]
        OL[Ollama]
    end

    B -->|HTTP JSON| R
    R --> SV --> M --> PG
    SV --> AIM
    AIM --> JB
    AIM --> CH
    AIM --> OL
```

## 8. Diagramme entité-relation (base de données)

```mermaid
erDiagram
    USERS ||--o{ SUBSCRIPTIONS : possede
    PLANS ||--o{ SUBSCRIPTIONS : concerne
    SUBSCRIPTIONS ||--o{ USAGE_RECORDS : genere
    SUBSCRIPTIONS ||--o{ INVOICES : facture
    USERS ||--o{ TICKETS : cree
    USERS |o--o{ TICKETS : traite
    TICKETS ||--o{ TICKET_MESSAGES : contient
    TICKETS ||--o{ TICKET_STATUS_HISTORY : historise
    USERS ||--o{ TICKET_MESSAGES : ecrit
    USERS ||--o{ TICKET_STATUS_HISTORY : modifie
    USERS ||--o{ CHAT_SESSIONS : ouvre
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contient

    USERS {
        int id PK
        string email UK
        string hashed_password
        string full_name
        string phone
        string role
        bool is_active
        timestamptz created_at
        timestamptz updated_at
    }
    PLANS {
        int id PK
        string name UK
        text description
        numeric monthly_price_mad
        numeric data_gb
        int voice_minutes
        int sms_count
        bool is_active
    }
    SUBSCRIPTIONS {
        int id PK
        int user_id FK
        int plan_id FK
        string phone_number UK
        string status
        date start_date
        date end_date
    }
    USAGE_RECORDS {
        int id PK
        int subscription_id FK
        date period_month
        numeric data_used_gb
        int voice_used_minutes
        int sms_used
        bool is_simulated
    }
    INVOICES {
        int id PK
        int subscription_id FK
        string invoice_number UK
        date period_month
        numeric amount_mad
        string status
        date due_date
        timestamptz paid_at
        bool is_simulated
    }
    TICKETS {
        int id PK
        string reference UK
        int customer_id FK
        int assigned_agent_id FK
        string subject
        text description
        string category
        string category_source
        numeric ai_confidence
        string priority
        string status
        timestamptz created_at
        timestamptz updated_at
        timestamptz resolved_at
    }
    TICKET_MESSAGES {
        int id PK
        int ticket_id FK
        int author_id FK
        text content
        bool is_internal
        timestamptz created_at
    }
    TICKET_STATUS_HISTORY {
        int id PK
        int ticket_id FK
        string old_status
        string new_status
        int changed_by FK
        timestamptz changed_at
    }
    KB_DOCUMENTS {
        int id PK
        string title
        text content
        string source
        timestamptz created_at
    }
    CHAT_SESSIONS {
        int id PK
        int user_id FK
        timestamptz created_at
    }
    CHAT_MESSAGES {
        int id PK
        int session_id FK
        string role
        text content
        jsonb sources
        timestamptz created_at
    }
```

## 9. Pipeline du chatbot RAG

```mermaid
flowchart LR
    subgraph Indexation["Indexation (hors ligne)"]
        D1[Documents .md<br/>knowledge_base/] --> D2[Découpage<br/>en chunks]
        D2 --> D3[Embeddings]
        D3 --> D4[(ChromaDB)]
    end
    subgraph Requete["Requête (en ligne)"]
        Q1[Question] --> Q2[Embedding]
        Q2 --> Q3[Recherche top-k]
        D4 --> Q3
        Q3 --> Q4{Score suffisant ?}
        Q4 -- oui --> Q5[Prompt + passages]
        Q5 --> Q6[LLM Ollama]
        Q6 --> Q7[Réponse + sources]
        Q4 -- non --> Q8["Je ne sais pas<br/>+ proposer un ticket"]
    end
```
