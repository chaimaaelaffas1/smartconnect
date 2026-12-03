import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";

import {
  deleteChatSession,
  getChatSession,
  listChatSessions,
  sendChatMessage,
} from "../api/chat";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { LinkButton } from "../components/ui/LinkButton";
import { PageHeader } from "../components/ui/PageHeader";
import { Select } from "../components/ui/Select";
import { Spinner } from "../components/ui/Spinner";
import { Textarea } from "../components/ui/Textarea";
import { useFetch } from "../hooks/useFetch";
import { useToast } from "../hooks/useToast";
import type { ChatMode, ChatSource } from "../types";
import { getErrorMessage } from "../utils/errors";
import { formatDateTime } from "../utils/format";

interface UiMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
  mode?: ChatMode;
  fallback?: boolean;
}

const MIN_LENGTH = 2;
const MAX_LENGTH = 1000;

const SUGGESTIONS = [
  "Comment activer ma carte SIM ?",
  "Que se passe-t-il si je dépasse ma data ?",
  "Comment lire ma facture ?",
  "Comment déposer une réclamation ?",
];

// Provenance de la réponse, affichée sous chaque bulle (transparence)
const MODE_LABELS: Record<ChatMode, string> = {
  llm: "Réponse rédigée par le modèle local à partir de la base de connaissances.",
  extractive:
    "Extraits de la base de connaissances (le modèle de langage n'a pas été utilisé).",
  none: "",
};

export function ChatPage() {
  const { notify } = useToast();
  const sessions = useFetch(() => listChatSessions(), []);

  const [sessionId, setSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const nextId = useRef(1); // identifiants locaux des bulles (clés React)
  const endRef = useRef<HTMLDivElement | null>(null);

  // Défilement automatique vers le dernier message
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, sending]);

  function newConversation() {
    setSessionId(null);
    setMessages([]);
    setInput("");
    setError(null);
  }

  async function openSession(id: number) {
    setError(null);
    try {
      const detail = await getChatSession(id);
      setSessionId(detail.id);
      setMessages(
        detail.messages.map((message) => ({
          id: nextId.current++,
          role: message.role,
          content: message.content,
          sources: message.sources ?? undefined,
        })),
      );
    } catch (err) {
      notify("error", getErrorMessage(err));
    }
  }

  async function send(text: string) {
    if (sending) return;
    const question = text.trim();
    if (question.length < MIN_LENGTH) {
      setError("Votre question est trop courte.");
      return;
    }
    if (question.length > MAX_LENGTH) {
      setError(
        `Votre question est trop longue (${MAX_LENGTH} caractères maximum).`,
      );
      return;
    }

    setError(null);
    setSending(true);
    setInput("");
    const userMessage: UiMessage = {
      id: nextId.current++,
      role: "user",
      content: question,
    };
    setMessages((current) => [...current, userMessage]); // affichage immédiat (optimiste)

    try {
      const response = await sendChatMessage(question, sessionId);
      setMessages((current) => [
        ...current,
        {
          id: nextId.current++,
          role: "assistant",
          content: response.answer,
          sources: response.sources,
          mode: response.mode,
          fallback: response.fallback,
        },
      ]);
      setSessionId(response.session_id);
      sessions.reload(); // met à jour la liste des conversations
    } catch (err) {
      // Échec : on retire la bulle optimiste et on rend la question à l'utilisateur
      setMessages((current) =>
        current.filter((message) => message.id !== userMessage.id),
      );
      setInput(question);
      setError(getErrorMessage(err));
    } finally {
      setSending(false);
    }
  }

  async function removeSession() {
    if (sessionId === null) return;
    if (
      !window.confirm(
        "Supprimer cette conversation ? Cette action est définitive.",
      )
    )
      return;
    try {
      await deleteChatSession(sessionId);
      notify("success", "Conversation supprimée.");
      newConversation();
      sessions.reload();
    } catch (err) {
      notify("error", getErrorMessage(err));
    }
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    // Entrée envoie ; Maj + Entrée insère un retour à la ligne
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void send(input);
    }
  }

  const sessionOptions = [
    { value: "", label: "Nouvelle conversation" },
    ...(sessions.data ?? []).map((session) => ({
      value: String(session.id),
      label: `${session.title} — ${formatDateTime(session.created_at)}`,
    })),
  ];

  return (
    <div>
      <PageHeader
        title="Assistant IA"
        subtitle="Posez vos questions : l'assistant répond à partir de la base de connaissances SmartConnect."
      />

      <Card className="mb-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <Select
            label="Conversation"
            className="flex-1"
            value={sessionId === null ? "" : String(sessionId)}
            onChange={(event) =>
              event.target.value === ""
                ? newConversation()
                : void openSession(Number(event.target.value))
            }
            options={sessionOptions}
          />
          <div className="flex gap-2">
            <Button variant="secondary" onClick={newConversation}>
              Nouvelle
            </Button>
            <Button
              variant="danger"
              disabled={sessionId === null}
              onClick={() => void removeSession()}
            >
              Supprimer
            </Button>
          </div>
        </div>
      </Card>

      <Card>
        {/* Zone des messages : role="log" annonce les nouveaux messages aux lecteurs d'écran */}
        <div
          className="h-[28rem] space-y-4 overflow-y-auto pr-1"
          role="log"
          aria-live="polite"
        >
          {messages.length === 0 && (
            <div className="space-y-4">
              <div className="max-w-[85%] rounded-2xl rounded-tl-sm bg-gray-100 px-4 py-3 text-sm text-gray-800">
                Bonjour ! Posez-moi une question sur vos forfaits, votre
                facture, votre carte SIM, votre connexion ou vos réclamations.
              </div>
              <div className="flex flex-wrap gap-2">
                {SUGGESTIONS.map((suggestion) => (
                  <Button
                    key={suggestion}
                    variant="secondary"
                    size="sm"
                    disabled={sending}
                    onClick={() => void send(suggestion)}
                  >
                    {suggestion}
                  </Button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message) =>
            message.role === "user" ? (
              <div key={message.id} className="flex justify-end">
                <div className="max-w-[85%] whitespace-pre-wrap break-words rounded-2xl rounded-tr-sm bg-brand-600 px-4 py-3 text-sm text-white">
                  {message.content}
                </div>
              </div>
            ) : (
              <div key={message.id} className="flex justify-start">
                <div className="max-w-[85%] space-y-2">
                  <div className="whitespace-pre-wrap break-words rounded-2xl rounded-tl-sm bg-gray-100 px-4 py-3 text-sm text-gray-800">
                    {message.content}
                  </div>

                  {message.sources && message.sources.length > 0 && (
                    <div className="flex flex-wrap items-center gap-1.5 text-xs text-gray-500">
                      <span>Sources :</span>
                      {message.sources.map((source) => (
                        <Badge
                          key={source.title}
                          className="bg-indigo-50 text-indigo-700"
                        >
                          {source.title}
                        </Badge>
                      ))}
                    </div>
                  )}

                  {message.mode && MODE_LABELS[message.mode] !== "" && (
                    <p className="text-xs text-gray-400">
                      {MODE_LABELS[message.mode]}
                    </p>
                  )}

                  {message.fallback && (
                    <div className="flex flex-wrap items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                      <span>
                        L'assistant ne peut pas vous aider sur ce point.
                      </span>
                      <LinkButton
                        to="/app/tickets/new"
                        variant="secondary"
                        className="!px-3 !py-1 !text-xs"
                      >
                        Déposer une réclamation
                      </LinkButton>
                    </div>
                  )}
                </div>
              </div>
            ),
          )}

          {sending && (
            <div className="flex justify-start">
              <div className="flex items-center gap-3 rounded-2xl rounded-tl-sm bg-gray-100 px-4 py-3 text-sm text-gray-600">
                <Spinner size="sm" className="text-brand-600" />
                L'assistant réfléchit… (la première réponse peut prendre jusqu'à
                une minute)
              </div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        <div className="mt-4 space-y-3 border-t border-gray-200 pt-4">
          {error && <Alert type="error">{error}</Alert>}
          <Textarea
            label="Votre question"
            rows={2}
            maxLength={MAX_LENGTH}
            value={input}
            disabled={sending}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={handleKeyDown}
            hint="Entrée pour envoyer, Maj + Entrée pour aller à la ligne."
          />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs text-gray-500">
              Assistant automatique : il peut se tromper. N'y saisissez aucune
              information confidentielle (mot de passe, code PIN ou PUK).
            </p>
            <Button loading={sending} onClick={() => void send(input)}>
              Envoyer
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
