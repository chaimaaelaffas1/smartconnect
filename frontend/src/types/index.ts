// Types de l'API SmartConnect (voir backend/app/schemas).

// --- Valeurs énumérées (identiques au backend) ---
export type Role = "client" | "agent" | "admin";
export type TicketStatus =
  | "open"
  | "in_progress"
  | "waiting_customer"
  | "resolved"
  | "closed";
export type TicketPriority = "low" | "medium" | "high" | "urgent";
export type TicketCategory =
  | "billing"
  | "mobile_network"
  | "internet_fiber"
  | "plan_offer"
  | "sim_activation"
  | "customer_service"
  | "other";
export type CategorySource = "ai" | "manual";
export type InvoiceStatus = "pending" | "paid" | "overdue";
export type SubscriptionStatus = "active" | "suspended" | "terminated";

// --- Générique : réponse paginée ---
export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

// --- Authentification et utilisateurs ---
export interface User {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  role: Role;
  is_active: boolean;
  created_at: string;
}

/** Réponse de /auth/login et /auth/refresh : le jeton de rafraîchissement est dans un cookie HttpOnly. */
export interface AccessToken {
  access_token: string;
  token_type: string;
}


export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
  phone?: string | null;
}

// --- Forfaits, abonnements ---
export interface Plan {
  id: number;
  name: string;
  description: string | null;
  monthly_price_mad: number;
  data_gb: number;
  voice_minutes: number;
  sms_count: number;
  is_active: boolean;
}

export interface PlanPayload {
  name: string;
  description?: string | null;
  monthly_price_mad: number;
  data_gb: number;
  voice_minutes: number;
  sms_count: number;
}

export interface Subscription {
  id: number;
  user_id: number;
  plan: Plan;
  phone_number: string;
  status: SubscriptionStatus;
  start_date: string;
  end_date: string | null;
}

// --- Consommation (simulée) ---
export interface UsageSummary {
  subscription_id: number;
  phone_number: string;
  plan_name: string;
  period_month: string;
  data_used_gb: number;
  data_included_gb: number;
  voice_used_minutes: number;
  voice_included_minutes: number;
  sms_used: number;
  sms_included: number;
  is_simulated: boolean;
}

export interface UsageHistoryItem {
  subscription_id: number;
  phone_number: string;
  period_month: string;
  data_used_gb: number;
  voice_used_minutes: number;
  sms_used: number;
  is_simulated: boolean;
}

// --- Factures (simulées) ---
export interface Invoice {
  id: number;
  subscription_id: number;
  phone_number: string;
  invoice_number: string;
  period_month: string;
  amount_mad: number;
  status: InvoiceStatus;
  due_date: string;
  paid_at: string | null;
  is_simulated: boolean;
}

// --- Tickets ---
export interface Ticket {
  id: number;
  reference: string;
  customer_id: number;
  customer_name: string;
  assigned_agent_id: number | null;
  assigned_agent_name: string | null;
  subject: string;
  description: string;
  category: TicketCategory;
  category_source: CategorySource;
  ai_confidence: number | null;
  priority: TicketPriority;
  status: TicketStatus;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}

export interface TicketMessage {
  id: number;
  ticket_id: number;
  author_id: number;
  author_name: string;
  author_role: Role;
  content: string;
  is_internal: boolean;
  created_at: string;
}

export interface TicketHistoryItem {
  id: number;
  old_status: TicketStatus | null;
  new_status: TicketStatus;
  changed_by: number;
  changed_by_name: string;
  changed_at: string;
}

// --- IA ---
export interface ClassifyResult {
  category: TicketCategory;
  confidence: number;
  suggested_priority: TicketPriority;
}

// --- Statistiques (admin) ---
export interface OverviewStats {
  total_tickets: number;
  active_tickets: number;
  done_tickets: number;
  unassigned_active_tickets: number;
  avg_resolution_hours: number | null;
  total_clients: number;
  ai_corrected_tickets: number;
  ai_accuracy_rate: number | null;
}

export interface CountItem {
  key: string;
  count: number;
}

export interface DayCount {
  day: string;
  count: number;
}

export interface AgentWorkload {
  agent_id: number;
  agent_name: string;
  active_tickets: number;
  done_tickets: number;
}


// --- Chatbot ---
export type ChatMode = "llm" | "extractive" | "none";

export interface ChatSource {
  title: string;
  source: string | null;
  score: number;
}

export interface ChatResponse {
  session_id: number;
  answer: string;
  sources: ChatSource[];
  fallback: boolean;
  mode: ChatMode;
}

export interface ChatMessageItem {
  id: number;
  role: "user" | "assistant";
  content: string;
  sources: ChatSource[] | null;
  created_at: string;
}

export interface ChatSessionSummary {
  id: number;
  created_at: string;
  title: string;
  message_count: number;
}

export interface ChatSessionDetail {
  id: number;
  created_at: string;
  messages: ChatMessageItem[];
}

// --- Base de connaissances et état de l'IA (administration) ---
export interface KbDocument {
  id: number;
  title: string;
  content: string;
  source: string | null;
  created_at: string;
}

export interface ReindexResult {
  documents: number;
  chunks: number;
  mode: string;
  duration_ms: number;
}

export interface AiStatus {
  classifier: {
    engine: "ml" | "rules";
    model_name?: string | null;
    trained_at?: string | null;
    metrics?: {
      synthetic_test?: { accuracy: number; f1_macro: number };
      handwritten?: { accuracy: number; f1_macro: number };
    } | null;
    disclaimer?: string | null;
    confidence_threshold: number;
    review_threshold: number;
  };
  rag: {
    mode: "embeddings" | "tfidf";
    embedding_model: string | null;
    documents: number;
    chunks: number | null;
    index_stale: boolean;
    last_indexed_at: string | null;
    min_score: number;
    error: string | null;
  };
  llm: {
    mode: "ollama" | "extractive";
    model: string | null;
    reachable: boolean | null;
    model_installed: boolean | null;
  };
}
