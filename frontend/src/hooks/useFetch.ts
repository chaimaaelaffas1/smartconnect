import { useCallback, useEffect, useState } from "react";
import type { DependencyList } from "react";

import { getErrorMessage } from "../utils/errors";

export interface FetchState<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  reload: () => void;
}

/**
 * Appelle `fetcher` au premier affichage, puis chaque fois qu'une valeur de `deps` change
 * (ou quand `reload()` est appelé).
 *
 * Exemple :
 *   const { data, loading, error, reload } = useFetch(() => listTickets({ page }), [page]);
 */
export function useFetch<T>(fetcher: () => Promise<T>, deps: DependencyList): FetchState<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadCounter, setReloadCounter] = useState(0);

  useEffect(() => {
    // "cancelled" empêche une réponse tardive (page déjà changée ou composant démonté)
    // d'écraser l'état avec des données périmées.
    let cancelled = false;
    setLoading(true);
    setError(null);

    fetcher()
      .then((result) => {
        if (!cancelled) setData(result);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(getErrorMessage(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
    // `fetcher` est recréé à chaque affichage : on ne dépend que de `deps` fournies par l'appelant.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, reloadCounter]);

  const reload = useCallback(() => setReloadCounter((counter) => counter + 1), []);

  return { data, loading, error, reload };
}
