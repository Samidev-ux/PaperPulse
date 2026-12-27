import type { FormEvent, ReactNode } from "react";

import type { Action } from "../hooks/useAction";
import { Notice } from "./Notice";

interface Props {
  title: string;
  submitLabel: string;
  action: Action;
  onSubmit: () => void;
  children: ReactNode;
  footer: ReactNode;
}

/** The card shared by the login and sign-up pages. */
export function AuthForm({ title, submitLabel, action, onSubmit, children, footer }: Props) {
  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit();
  }

  return (
    <main className="auth">
      <form className="card auth-card" onSubmit={submit}>
        <p className="brand">PaperPulse</p>
        <h1>{title}</h1>
        <Notice error={action.error} message={action.message} />
        {children}
        <button type="submit" className="button-primary" disabled={action.busy}>
          {submitLabel}
        </button>
        <p className="muted">{footer}</p>
      </form>
    </main>
  );
}
