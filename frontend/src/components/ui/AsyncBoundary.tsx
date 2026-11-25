import type { ReactNode } from "react";

import { Alert } from "./Alert";
import { Button } from "./Button";
import { Spinner } from "./Spinner";

interface AsyncBoundaryProps {
  loading: boolean;
  error: string | null;
  /** Code HTTP de l'erreur : pour 403 et 404, « Réessayer » est inutile et n'est pas proposé. */
  errorStatus?: number | null;
  onRetry?: () => void;
  children: ReactNode;
}

const NO_RETRY_STATUSES = [403, 404];

/**
 * Spinner pendant le chargement, erreur (avec « Réessayer » si pertinent) en cas d'échec,
 * contenu sinon. À utiliser avec : loading={q.loading && q.data === null}
 */
export function AsyncBoundary({
  loading,
  error,
  errorStatus = null,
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
    const canRetry =
      onRetry !== undefined &&
      (errorStatus === null || !NO_RETRY_STATUSES.includes(errorStatus));
    return (
      <Alert
        type={errorStatus === 404 || errorStatus === 403 ? "warning" : "error"}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span>{error}</span>
          {canRetry && (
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
