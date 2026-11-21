import { Alert } from "../components/ui/Alert";
import { PageHeader } from "../components/ui/PageHeader";

export function ChatPage() {
  return (
    <div>
      <PageHeader
        title="Assistant IA"
        subtitle="Posez vos questions, l'assistant vous répond à partir d'une base de connaissances."
      />
      <Alert type="info">
        <strong>Fonctionnalité à venir.</strong> Le chatbot (RAG + modèle local
        Ollama) est développé en phase 06. En attendant, vous pouvez déposer une
        réclamation depuis « Mes réclamations ».
      </Alert>
    </div>
  );
}
