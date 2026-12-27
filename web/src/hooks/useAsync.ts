import { useCallback, useEffect, useState } from "react";

export interface Async<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
  reload: () => void;
}

/** The last answer, and which request it answered. */
interface Settled<T> {
  data: T | null;
  error: string | null;
  load?: () => Promise<T>;
  version?: number;
}

/**
 * Loads data when `load` changes; wrap `load` in useCallback.
 * Old data stays on screen while the next arrives, and late answers are ignored.
 */
export function useAsync<T>(load: () => Promise<T>): Async<T> {
  const [version, setVersion] = useState(0);
  const [settled, setSettled] = useState<Settled<T>>({ data: null, error: null });

  useEffect(() => {
    let current = true;
    load().then(
      (data) => current && setSettled({ data, error: null, load, version }),
      (failure: Error) =>
        current && setSettled({ data: null, error: failure.message, load, version }),
    );
    return () => {
      current = false;
    };
  }, [load, version]);

  const reload = useCallback(() => setVersion((value) => value + 1), []);
  const loading = settled.load !== load || settled.version !== version;
  return { data: settled.data, error: loading ? null : settled.error, loading, reload };
}
