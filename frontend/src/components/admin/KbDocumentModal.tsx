import { useState } from "react";
import type { FormEvent } from "react";

import { createKbDocument } from "../../api/kb";
import { useToast } from "../../hooks/useToast";
import { getErrorMessage } from "../../utils/errors";
import { validateLength } from "../../utils/validators";
import { Alert } from "../ui/Alert";
import { Button } from "../ui/Button";
import { Input } from "../ui/Input";
import { Modal } from "../ui/Modal";
import { Textarea } from "../ui/Textarea";

interface KbDocumentModalProps {
  onClose: () => void;
  onSaved: () => void;
}

export function KbDocumentModal({ onClose, onSaved }: KbDocumentModalProps) {
  const { notify } = useToast();
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [errors, setErrors] = useState<{ title?: string; content?: string }>(
    {},
  );
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError(null);

    // Mêmes bornes que le Back-End : titre 3-200, contenu 20-20 000
    const next = {
      title: validateLength(title, "Le titre", 3, 200) ?? undefined,
      content: validateLength(content, "Le contenu", 20, 20000) ?? undefined,
    };
    setErrors(next);
    if (next.title || next.content) return;

    setSubmitting(true);
    try {
      await createKbDocument({ title: title.trim(), content: content.trim() });
      notify(
        "success",
        "Document ajouté. Pensez à reconstruire l'index pour le rendre interrogeable.",
      );
      onSaved();
    } catch (error) {
      setSubmitError(getErrorMessage(error)); // ex. 409 « Un document porte déjà ce titre. »
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open
      title="Nouveau document"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Annuler
          </Button>
          <Button type="submit" form="kb-form" loading={submitting}>
            Enregistrer
          </Button>
        </>
      }
    >
      <form
        id="kb-form"
        onSubmit={handleSubmit}
        className="space-y-4"
        noValidate
      >
        {submitError && <Alert type="error">{submitError}</Alert>}
        <Input
          label="Titre"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          error={errors.title}
        />
        <Textarea
          label="Contenu"
          rows={9}
          value={content}
          onChange={(event) => setContent(event.target.value)}
          error={errors.content}
          hint="Un sujet par document, en paragraphes courts. Seuls les faits écrits ici pourront être donnés par le chatbot."
        />
      </form>
    </Modal>
  );
}
