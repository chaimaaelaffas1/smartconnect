
import { useCallback, useEffect, useState } from "react";
import type { DependencyList } from "react";

import { getErrorMessage, getErrorStatus } from "../utils/errors";

export interface FetchState<T> {
  data: T | null;
  loading: boolean;
  error: string | null;

  /** Code HTTP de l'erreur (403, 404, 500…) ; null pour une erreur réseau ou s'il n'y a pas d'erreur */
  errorStatus: number | null;

  reload: () => void;
}

interface InternalFetchState<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  errorStatus: number | null;
}

/**
 * Appelle fetcher au premier affichage, puis chaque fois qu'une valeur
 * de deps change (ou quand reload() est appelé).
 */
export function useFetch<T>(
  fetcher: () => Promise<T>,
  deps: DependencyList
): FetchState<T> {
  const [state, setState] = useState<InternalFetchState<T>>({
    data: null,
    loading: true,
    error: null,
    errorStatus: null,
  });

  const [reloadCounter, setReloadCounter] = useState(0);

  useEffect(() => {
    let cancelled = false;

    const executeFetch = async () => {
      try {
        const result = await fetcher();

        if (!cancelled) {
          setState({
            data: result,
            loading: false,
            error: null,
            errorStatus: null,
          });
        }
      } catch (err: unknown) {
        if (!cancelled) {
          setState((previous) => ({
            ...previous,
            loading: false,
            error: getErrorMessage(err),
            errorStatus: getErrorStatus(err),
          }));
        }
      }
    };

    executeFetch();

    return () => {
      cancelled = true;
    };

    // fetcher peut être recréé à chaque rendu.
    // On dépend uniquement des deps fournies par l'appelant.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, reloadCounter]);

  const reload = useCallback(() => {
    setState((previous) => ({
      ...previous,
      loading: true,
      error: null,
      errorStatus: null,
    }));

    setReloadCounter((counter) => counter + 1);
  }, []);

  return {
    ...state,
    reload,
  };
}
