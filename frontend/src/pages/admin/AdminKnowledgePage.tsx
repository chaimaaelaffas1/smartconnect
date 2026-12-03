import { useState } from "react";
import type { ReactNode } from "react";

import { getAiStatus } from "../../api/ai";
import { deleteKbDocument, listKbDocuments, reindexKb } from "../../api/kb";
import { KbDocumentModal } from "../../components/admin/KbDocumentModal";
import { Alert } from "../../components/ui/Alert";
import { AsyncBoundary } from "../../components/ui/AsyncBoundary";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { Modal } from "../../components/ui/Modal";
import { PageHeader } from "../../components/ui/PageHeader";
import { useFetch } from "../../hooks/useFetch";
import { useToast } from "../../hooks/useToast";
import type { AiStatus, KbDocument } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import {
  formatDate,
  formatDateTime,
  formatNumber,
  formatPercent,
} from "../../utils/format";

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-4">
      <dt className="text-gray-500">{label}</dt>
      <dd className="text-right font-medium text-gray-900">{children}</dd>
    </div>
  );
}

function StatusBadge({
  ok,
  okText,
  koText,
}: {
  ok: boolean | null;
  okText: string;
  koText: string;
}) {
  if (ok === null) return <Badge>—</Badge>;
  return (
    <Badge
      className={ok ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"}
    >
      {ok ? okText : koText}
    </Badge>
  );
}

export function AdminKnowledgePage() {
  const { notify } = useToast();
  const status = useFetch(() => getAiStatus(), []);
  const documents = useFetch(() => listKbDocuments(), []);

  const [creating, setCreating] = useState(false);
  const [viewing, setViewing] = useState<KbDocument | null>(null);
  const [reindexing, setReindexing] = useState(false);

  async function reindex() {
    setReindexing(true);
    try {
      const result = await reindexKb();
      notify(
        "success",
        `Index reconstruit : ${result.documents} documents, ${result.chunks} morceaux (${formatNumber(result.duration_ms / 1000, 1)} s).`,
      );
      status.reload();
    } catch (error) {
      notify("error", getErrorMessage(error));
    } finally {
      setReindexing(false);
    }
  }

  async function remove(document: KbDocument) {
    if (!window.confirm(`Supprimer le document « ${document.title} » ?`))
      return;
    try {
      await deleteKbDocument(document.id);
      notify("success", "Document supprimé. Pensez à reconstruire l'index.");
      documents.reload();
      status.reload();
    } catch (error) {
      notify("error", getErrorMessage(error));
    }
  }

  const ai: AiStatus | null = status.data;

  return (
    <div>
      <PageHeader
        title="Base de connaissances"
        subtitle="Documents du chatbot et état des moteurs d'IA."
        actions={
          <>
            <Button
              variant="secondary"
              loading={reindexing}
              onClick={() => void reindex()}
            >
              Reconstruire l'index
            </Button>
            <Button onClick={() => setCreating(true)}>Nouveau document</Button>
          </>
        }
      />

      {/* ---------- État des moteurs d'IA ---------- */}
      <AsyncBoundary
        loading={status.loading && ai === null}
        error={status.error}
        onRetry={status.reload}
      >
        {ai && (
          <>
            {ai.rag.index_stale && (
              <Alert type="warning" className="mb-4">
                Des documents ont été modifiés depuis la dernière indexation :
                le chatbot ne les voit pas encore.{" "}
                <strong>Reconstruisez l'index.</strong>
              </Alert>
            )}
            {ai.rag.error && (
              <Alert type="error" className="mb-4">
                Moteur de recherche indisponible : {ai.rag.error}
              </Alert>
            )}

            <div className="grid gap-4 lg:grid-cols-3">
              <Card title="Classifieur de réclamations">
                <dl className="space-y-2 text-sm">
                  <Row label="Moteur">
                    <Badge
                      className={
                        ai.classifier.engine === "ml"
                          ? "bg-green-100 text-green-800"
                          : "bg-amber-100 text-amber-800"
                      }
                    >
                      {ai.classifier.engine === "ml"
                        ? "Machine learning"
                        : "Règles (repli)"}
                    </Badge>
                  </Row>
                  {ai.classifier.model_name && (
                    <Row label="Modèle">{ai.classifier.model_name}</Row>
                  )}
                  {ai.classifier.trained_at && (
                    <Row label="Entraîné le">
                      {formatDate(ai.classifier.trained_at)}
                    </Row>
                  )}
                  {ai.classifier.metrics?.synthetic_test && (
                    <Row label="F1 macro (synthétique)">
                      {formatPercent(
                        ai.classifier.metrics.synthetic_test.f1_macro,
                      )}
                    </Row>
                  )}
                  {ai.classifier.metrics?.handwritten && (
                    <Row label="F1 macro (écrit à la main)">
                      {formatPercent(
                        ai.classifier.metrics.handwritten.f1_macro,
                      )}
                    </Row>
                  )}
                  <Row label="Seuils de confiance">
                    {formatNumber(ai.classifier.confidence_threshold, 2)} /{" "}
                    {formatNumber(ai.classifier.review_threshold, 2)}
                  </Row>
                </dl>
                {ai.classifier.disclaimer && (
                  <p className="mt-3 text-xs text-amber-700">
                    {ai.classifier.disclaimer}
                  </p>
                )}
              </Card>

              <Card title="Recherche (RAG)">
                <dl className="space-y-2 text-sm">
                  <Row label="Méthode">
                    {ai.rag.mode === "embeddings"
                      ? "Embeddings + ChromaDB"
                      : "TF-IDF (plan B)"}
                  </Row>
                  {ai.rag.embedding_model && (
                    <Row label="Modèle d'embeddings">
                      {ai.rag.embedding_model.split("/").pop()}
                    </Row>
                  )}
                  <Row label="Documents">{ai.rag.documents}</Row>
                  <Row label="Morceaux indexés">{ai.rag.chunks ?? "—"}</Row>
                  <Row label="Seuil de pertinence">
                    {formatNumber(ai.rag.min_score, 2)}
                  </Row>
                  <Row label="Index">
                    <StatusBadge
                      ok={ai.rag.error ? false : !ai.rag.index_stale}
                      okText="À jour"
                      koText="À reconstruire"
                    />
                  </Row>
                  {ai.rag.last_indexed_at && (
                    <Row label="Dernière indexation">
                      {formatDateTime(ai.rag.last_indexed_at)}
                    </Row>
                  )}
                </dl>
              </Card>

              <Card title="Modèle de langage">
                <dl className="space-y-2 text-sm">
                  <Row label="Mode">
                    {ai.llm.mode === "ollama"
                      ? "Ollama (local)"
                      : "Sans modèle (extractif)"}
                  </Row>
                  {ai.llm.model && <Row label="Modèle">{ai.llm.model}</Row>}
                  {ai.llm.mode === "ollama" && (
                    <>
                      <Row label="Ollama">
                        <StatusBadge
                          ok={ai.llm.reachable}
                          okText="Joignable"
                          koText="Injoignable"
                        />
                      </Row>
                      <Row label="Modèle installé">
                        <StatusBadge
                          ok={ai.llm.model_installed}
                          okText="Oui"
                          koText="Non"
                        />
                      </Row>
                    </>
                  )}
                </dl>
                {ai.llm.mode === "ollama" && ai.llm.reachable === false && (
                  <p className="mt-3 text-xs text-gray-500">
                    Le chatbot répond alors en mode « extraits de la base de
                    connaissances ».
                  </p>
                )}
              </Card>
            </div>
          </>
        )}
      </AsyncBoundary>

      {/* ---------- Documents ---------- */}
      <div className="mt-6">
        <AsyncBoundary
          loading={documents.loading && documents.data === null}
          error={documents.error}
          onRetry={documents.reload}
        >
          {documents.data && documents.data.length > 0 ? (
            <Card title={`Documents (${documents.data.length})`}>
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200 text-sm">
                  <thead className="bg-gray-50 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
                    <tr>
                      <th className="px-3 py-3">Titre</th>
                      <th className="hidden px-3 py-3 md:table-cell">Source</th>
                      <th className="hidden px-3 py-3 text-right sm:table-cell">
                        Taille
                      </th>
                      <th className="hidden px-3 py-3 lg:table-cell">
                        Ajouté le
                      </th>
                      <th className="px-3 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {documents.data.map((document) => (
                      <tr key={document.id} className="hover:bg-gray-50">
                        <td className="px-3 py-3 font-medium text-gray-900">
                          {document.title}
                        </td>
                        <td className="hidden whitespace-nowrap px-3 py-3 text-xs text-gray-500 md:table-cell">
                          {document.source ?? "—"}
                        </td>
                        <td className="hidden whitespace-nowrap px-3 py-3 text-right text-gray-500 sm:table-cell">
                          {formatNumber(document.content.length)} car.
                        </td>
                        <td className="hidden whitespace-nowrap px-3 py-3 text-gray-500 lg:table-cell">
                          {formatDate(document.created_at)}
                        </td>
                        <td className="px-3 py-3">
                          <div className="flex justify-end gap-2">
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() => setViewing(document)}
                            >
                              Voir
                            </Button>
                            <Button
                              size="sm"
                              variant="danger"
                              onClick={() => void remove(document)}
                            >
                              Supprimer
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          ) : (
            <EmptyState
              title="Aucun document"
              description="Chargez les documents de départ avec « python -m app.db.seed_kb --reindex » ou ajoutez-en un."
            />
          )}
        </AsyncBoundary>
      </div>

      {creating && (
        <KbDocumentModal
          onClose={() => setCreating(false)}
          onSaved={() => {
            setCreating(false);
            documents.reload();
            status.reload();
          }}
        />
      )}
      {viewing && (
        <Modal
          open
          title={viewing.title}
          onClose={() => setViewing(null)}
          footer={
            <Button variant="secondary" onClick={() => setViewing(null)}>
              Fermer
            </Button>
          }
        >
          <p className="whitespace-pre-wrap break-words text-sm text-gray-700">
            {viewing.content}
          </p>
        </Modal>
      )}
    </div>
  );
}
