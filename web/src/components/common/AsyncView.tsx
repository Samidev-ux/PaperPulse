import type { ReactNode } from "react";

import type { Async } from "../../hooks/useAsync";
import { Notice } from "./Notice";

interface Props<T> {
  state: Async<T>;
  children: (data: T) => ReactNode;
}

/** The loading and error states every screen needs. */
export function AsyncView<T>({ state, children }: Props<T>) {
  if (state.error) {
    return (
      <>
        <Notice error={state.error} />
        <button type="button" onClick={state.reload}>
          Try again
        </button>
      </>
    );
  }
  if (state.data === null) return <p className="muted">Loading…</p>;
  return <div aria-busy={state.loading}>{children(state.data)}</div>;
}
