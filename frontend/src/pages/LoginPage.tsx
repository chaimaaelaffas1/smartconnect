import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { AuthLayout } from "../components/layout/AuthLayout";
import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { useAuth } from "../hooks/useAuth";
import { getErrorMessage } from "../utils/errors";
import { validateEmail } from "../utils/validators";
import { FullPageSpinner } from "../components/ui/Spinner";

import { safeRedirect } from "../utils/redirect";

// Comptes de DÉMONSTRATION (créés par le seed).
// Affichés uniquement en mode développement (npm run dev), jamais dans la version de production.
const DEMO_ACCOUNTS = [
  {
    label: "Client",
    email: "client1@smartconnect.test",
    password: "Demo12345",
  },
  { label: "Agent", email: "agent1@smartconnect.test", password: "Demo12345" },
  { label: "Admin", email: "admin@smartconnect.test", password: "Admin12345" },
];

export function LoginPage() {
  const { user, loading, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  // Page demandée avant la redirection vers /login (voir ProtectedRoute)
  const from = safeRedirect((location.state as { from?: string } | null)?.from);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<{ email?: string; password?: string }>(
    {},
  );
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (loading) return <FullPageSpinner />; // restauration de session en cours (cookie)

  // Déjà connecté : inutile d'afficher le formulaire
  if (user) return <Navigate to={from} replace />;

  function validate(): boolean {
    const next = {
      email: validateEmail(email) ?? undefined,
      password:
        password === "" ? "Le mot de passe est obligatoire." : undefined,
    };
    setErrors(next);
    return !next.email && !next.password;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); // empêche le rechargement de la page
    setSubmitError(null);
    if (!validate()) return;

    setSubmitting(true);
    try {
      await login(email, password);
      navigate(from, { replace: true });
    } catch (error) {
      setSubmitError(getErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title="Connexion"
      subtitle="Accédez à votre espace SmartConnect."
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        {submitError && <Alert type="error">{submitError}</Alert>}

        <Input
          label="Adresse e-mail"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          error={errors.email}
        />
        <Input
          label="Mot de passe"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          error={errors.password}
        />

        <Button type="submit" loading={submitting} className="w-full">
          Se connecter
        </Button>
      </form>

      <p className="mt-6 text-center text-sm text-gray-600">
        Pas encore de compte ?{" "}
        <Link
          to="/register"
          className="font-medium text-brand-600 hover:underline"
        >
          Créer un compte
        </Link>
      </p>

      {import.meta.env.DEV && (
        <div className="mt-6 rounded-lg border border-dashed border-gray-300 p-4">
          <p className="mb-2 text-xs font-medium uppercase tracking-wide text-gray-500">
            Comptes de démonstration (mode développement)
          </p>
          <div className="flex flex-wrap gap-2">
            {DEMO_ACCOUNTS.map((account) => (
              <Button
                key={account.email}
                variant="secondary"
                size="sm"
                onClick={() => {
                  setEmail(account.email);
                  setPassword(account.password);
                  setErrors({});
                }}
              >
                {account.label}
              </Button>
            ))}
          </div>
        </div>
      )}
    </AuthLayout>
  );
}
