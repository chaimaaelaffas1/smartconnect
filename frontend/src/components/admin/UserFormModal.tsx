import { useState } from "react";
import type { FormEvent } from "react";

import { createUser, updateUser } from "../../api/users";
import { Alert } from "../ui/Alert";
import { Button } from "../ui/Button";
import { Input } from "../ui/Input";
import { Modal } from "../ui/Modal";
import { Select } from "../ui/Select";
import { useToast } from "../../hooks/useToast";
import type { Role, User } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import { ROLES, ROLE_LABELS } from "../../utils/labels";
import {
  validateEmail,
  validateLength,
  validatePassword,
  validatePhone,
} from "../../utils/validators";

interface UserFormModalProps {
  /** null = création ; un utilisateur = modification */
  user: User | null;
  onClose: () => void;
  onSaved: () => void;
}

const ROLE_OPTIONS = ROLES.map((role) => ({
  value: role,
  label: ROLE_LABELS[role],
}));

interface FormErrors {
  fullName?: string;
  email?: string;
  phone?: string;
  password?: string;
}

export function UserFormModal({ user, onClose, onSaved }: UserFormModalProps) {
  const { notify } = useToast();
  const isEdit = user !== null;

  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [phone, setPhone] = useState(user?.phone ?? "");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<Role>(user?.role ?? "client");
  const [isActive, setIsActive] = useState(user?.is_active ?? true);
  const [errors, setErrors] = useState<FormErrors>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError(null);

    const next: FormErrors = {
      fullName: validateLength(fullName, "Le nom", 2, 150) ?? undefined,
      phone: validatePhone(phone) ?? undefined,
      // e-mail et mot de passe ne se saisissent qu'à la création
      email: isEdit ? undefined : (validateEmail(email) ?? undefined),
      password: isEdit ? undefined : (validatePassword(password) ?? undefined),
    };
    setErrors(next);
    if (Object.values(next).some((message) => message !== undefined)) return;

    setSubmitting(true);
    try {
      const cleanPhone = phone.trim() === "" ? null : phone.trim();
      if (user) {
        await updateUser(user.id, {
          full_name: fullName.trim(),
          phone: cleanPhone,
          role,
          is_active: isActive,
        });
        notify("success", "Utilisateur modifié.");
      } else {
        await createUser({
          email: email.trim(),
          password,
          full_name: fullName.trim(),
          phone: cleanPhone,
          role,
        });
        notify("success", "Utilisateur créé.");
      }
      onSaved();
    } catch (error) {
      setSubmitError(getErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open
      title={isEdit ? "Modifier l'utilisateur" : "Nouvel utilisateur"}
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Annuler
          </Button>
          {/* L'attribut "form" relie ce bouton (hors du <form>) au formulaire ci-dessous */}
          <Button type="submit" form="user-form" loading={submitting}>
            Enregistrer
          </Button>
        </>
      }
    >
      <form
        id="user-form"
        onSubmit={handleSubmit}
        className="space-y-4"
        noValidate
      >
        {submitError && <Alert type="error">{submitError}</Alert>}

        <Input
          label="Nom complet"
          value={fullName}
          onChange={(event) => setFullName(event.target.value)}
          error={errors.fullName}
        />
        <Input
          label="Adresse e-mail"
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          error={errors.email}
          disabled={isEdit}
          hint={
            isEdit
              ? "L'e-mail ne peut pas être modifié."
              : "Utilisez une adresse du type nom@example.com."
          }
        />
        <Input
          label="Téléphone (facultatif)"
          type="tel"
          value={phone}
          onChange={(event) => setPhone(event.target.value)}
          error={errors.phone}
        />
        {!isEdit && (
          <Input
            label="Mot de passe initial"
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            error={errors.password}
            hint="8 caractères minimum, avec minuscule, majuscule et chiffre."
          />
        )}
        <Select
          label="Rôle"
          value={role}
          onChange={(event) => setRole(event.target.value as Role)}
          options={ROLE_OPTIONS}
        />
        {isEdit && (
          <label className="flex items-center gap-2 text-sm text-gray-700">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(event) => setIsActive(event.target.checked)}
              className="h-4 w-4 rounded border-gray-300 text-brand-600"
            />
            Compte actif (décocher pour désactiver)
          </label>
        )}
      </form>
    </Modal>
  );
}
