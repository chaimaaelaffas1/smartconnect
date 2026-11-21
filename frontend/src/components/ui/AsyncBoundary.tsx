import type { ReactNode } from "react";

import { Alert } from "./Alert";
import { Button } from "./Button";
import { Spinner } from "./Spinner";

interface AsyncBoundaryProps {
  loading: boolean;
  error: string | null;
  onRetry?: () => void;
  children: ReactNode;
}

/**
 * Affiche un spinner pendant le chargement, une erreur avec bouton "Réessayer" en cas d'échec,
 * et le contenu sinon. À utiliser avec : loading={fetch.loading && fetch.data === null}
 * (on ne masque pas des données déjà affichées pendant un rechargement).
 */
export function AsyncBoundary({
  loading,
  error,
  onRetry,
  children,
}: AsyncBoundaryProps) {
  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <Spinner size="lg" className="text-brand-600" />
      </div>
    );
  }
  if (error) {
    return (
      <Alert type="error">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span>{error}</span>
          {onRetry && (
            <Button variant="secondary" size="sm" onClick={onRetry}>
              Réessayer
            </Button>
          )}
        </div>
      </Alert>
    );
  }
  return <>{children}</>;
}
