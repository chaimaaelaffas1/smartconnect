import { useState } from "react";
import type { FormEvent } from "react";

import { changePassword, updateMe } from "../api/auth";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { PageHeader } from "../components/ui/PageHeader";
import { useAuth } from "../hooks/useAuth";
import { useToast } from "../hooks/useToast";
import { getErrorMessage } from "../utils/errors";
import { formatDate } from "../utils/format";
import { ROLE_LABELS } from "../utils/labels";
import {
  validateLength,
  validatePassword,
  validatePhone,
} from "../utils/validators";

export function ProfilePage() {
  const { user, setUser, logout } = useAuth();
  const { notify } = useToast();

  // --- Formulaire « informations personnelles » ---
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [phone, setPhone] = useState(user?.phone ?? "");
  const [profileErrors, setProfileErrors] = useState<{
    fullName?: string;
    phone?: string;
  }>({});
  const [savingProfile, setSavingProfile] = useState(false);

  // --- Formulaire « mot de passe » ---
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordErrors, setPasswordErrors] = useState<{
    current?: string;
    next?: string;
    confirm?: string;
  }>({});
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [savingPassword, setSavingPassword] = useState(false);

  if (!user) return null;

  async function handleProfileSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next = {
      fullName: validateLength(fullName, "Le nom", 2, 150) ?? undefined,
      phone: validatePhone(phone) ?? undefined,
    };
    setProfileErrors(next);
    if (next.fullName || next.phone) return;

    setSavingProfile(true);
    try {
      const updated = await updateMe({
        full_name: fullName.trim(),
        phone: phone.trim() === "" ? null : phone.trim(),
      });
      setUser(updated); // met à jour le nom affiché dans la barre supérieure
      notify("success", "Profil mis à jour.");
    } catch (error) {
      notify("error", getErrorMessage(error));
    } finally {
      setSavingProfile(false);
    }
  }

  async function handlePasswordSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPasswordError(null);
    const next = {
      current:
        currentPassword === ""
          ? "Le mot de passe actuel est obligatoire."
          : undefined,
      next: validatePassword(newPassword) ?? undefined,
      confirm:
        confirmPassword !== newPassword
          ? "Les mots de passe ne correspondent pas."
          : undefined,
    };
    setPasswordErrors(next);
    if (next.current || next.next || next.confirm) return;

    setSavingPassword(true);
    try {
      await changePassword(currentPassword, newPassword);

      notify(
        "success",
        "Mot de passe modifié. Reconnectez-vous avec le nouveau mot de passe.",
      );

      logout(); // Le serveur a révoqué toutes les sessions.
    } catch (error) {
      setPasswordError(getErrorMessage(error));
    } finally {
      setSavingPassword(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Mon profil"
        subtitle="Gérez vos informations personnelles et votre mot de passe."
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Informations personnelles">
          <dl className="mb-4 space-y-2 text-sm">
            <div className="flex justify-between gap-4">
              <dt className="text-gray-500">E-mail</dt>
              <dd className="font-medium text-gray-900">{user.email}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-gray-500">Rôle</dt>
              <dd>
                <Badge className="bg-brand-100 text-brand-800">
                  {ROLE_LABELS[user.role]}
                </Badge>
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-gray-500">Membre depuis</dt>
              <dd className="font-medium text-gray-900">
                {formatDate(user.created_at)}
              </dd>
            </div>
          </dl>

          <form onSubmit={handleProfileSubmit} className="space-y-4" noValidate>
            <Input
              label="Nom complet"
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              error={profileErrors.fullName}
            />
            <Input
              label="Téléphone"
              type="tel"
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
              error={profileErrors.phone}
              placeholder="0612345678"
            />
            <Button type="submit" loading={savingProfile}>
              Enregistrer
            </Button>
          </form>
        </Card>

        <Card title="Changer le mot de passe">
          <form
            onSubmit={handlePasswordSubmit}
            className="space-y-4"
            noValidate
          >
            {passwordError && <Alert type="error">{passwordError}</Alert>}
            <Input
              label="Mot de passe actuel"
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(event) => setCurrentPassword(event.target.value)}
              error={passwordErrors.current}
            />
            <Input
              label="Nouveau mot de passe"
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              error={passwordErrors.next}
              hint="8 caractères minimum, avec une minuscule, une majuscule et un chiffre."
            />
            <Input
              label="Confirmer le nouveau mot de passe"
              type="password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              error={passwordErrors.confirm}
            />
            <Button type="submit" loading={savingPassword}>
              Modifier le mot de passe
            </Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
