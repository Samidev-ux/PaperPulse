import type { FormEvent, ReactNode } from "react";

import type { Action } from "../../hooks/useAction";
import { Notice } from "../common/Notice";

interface Props {
  title: string;
  submitLabel: string;
  action: Action;
  /** Shown until the form has an error of its own. */
  notice?: string | null;
  onSubmit: () => void;
  children: ReactNode;
  footer: ReactNode;
}

/** The card shared by the login and sign-up pages. */
export function AuthForm({ title, submitLabel, action, notice, onSubmit, children, footer }: Props) {
  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit();
  }

  return (
    <main className="auth">
      <form className="card auth-card" onSubmit={submit}>
        <p className="brand">PaperPulse</p>
        <h1>{title}</h1>
        <Notice error={action.error} message={notice} />
        {children}
        <button type="submit" className="button-primary" disabled={action.busy}>
          {submitLabel}
        </button>
        <p className="muted">{footer}</p>
      </form>
    </main>
  );
}
