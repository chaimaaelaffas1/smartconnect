
import { useCallback, useEffect, useState } from "react";
import type { DependencyList } from "react";

import { getErrorMessage } from "../utils/errors";

export interface FetchState<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  reload: () => void;
}

interface RequestState<T> {
  data: T | null;
  error: string | null;
  requestId: number;
}

export function useFetch<T>(
  fetcher: () => Promise<T>,
  deps: DependencyList,
): FetchState<T> {
  const [state, setState] = useState<RequestState<T>>({
    data: null,
    error: null,
    requestId: 0,
  });

  const [reloadCounter, setReloadCounter] = useState(0);
  const [completedRequestId, setCompletedRequestId] = useState(-1);

  const requestId = reloadCounter;

  useEffect(() => {
    let cancelled = false;

    fetcher()
      .then((result) => {
        if (!cancelled) {
          setState({
            data: result,
            error: null,
            requestId,
          });
          setCompletedRequestId(requestId);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setState((previous) => ({
            ...previous,
            error: getErrorMessage(err),
            requestId,
          }));
          setCompletedRequestId(requestId);
        }
      });

    return () => {
      cancelled = true;
    };

    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, reloadCounter]);

  const reload = useCallback(() => {
    setReloadCounter((counter) => counter + 1);
  }, []);

  const loading = completedRequestId !== requestId;

  return {
    data: state.data,
    loading,
    error: state.requestId === requestId ? state.error : null,
    reload,
  };
}
