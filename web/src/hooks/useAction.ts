import { useCallback, useState } from "react";

export interface Action {
  busy: boolean;
  error: string | null;
  message: string | null;
  /** Runs a server change. A returned string is shown as the success message. */
  run: (work: () => Promise<unknown>) => Promise<boolean>;
}

export function useAction(): Action {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const run = useCallback(async (work: () => Promise<unknown>) => {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const result = await work();
      setMessage(typeof result === "string" ? result : null);
      return true;
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Something went wrong.");
      return false;
    } finally {
      setBusy(false);
    }
  }, []);

  return { busy, error, message, run };
}
