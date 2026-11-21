import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 p-4 text-center">
      <p className="text-6xl font-bold text-brand-600">404</p>
      <h1 className="text-xl font-semibold text-gray-900">Page introuvable</h1>
      <p className="text-sm text-gray-500">
        L'adresse demandée n'existe pas ou a été déplacée.
      </p>
      <Link
        to="/app/dashboard"
        className="font-medium text-brand-600 hover:underline"
      >
        Retour à l'accueil
      </Link>
    </div>
  );
}
