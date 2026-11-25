import { LinkButton } from "../components/ui/LinkButton";

export function ForbiddenPage() {
  return (
    <div className="mx-auto max-w-lg py-16 text-center">
      <p className="text-6xl font-bold text-brand-600">403</p>
      <h1 className="mt-3 text-xl font-semibold text-gray-900">Accès refusé</h1>
      <p className="mt-2 text-sm text-gray-500">
        Votre rôle ne permet pas d'accéder à cette page.
      </p>
      <LinkButton to="/app/dashboard" className="mt-6">
        Retour au tableau de bord
      </LinkButton>
    </div>
  );
}
