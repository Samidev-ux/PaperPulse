import { useState } from "react";
import type { FormEvent } from "react";

import { sendEmailCode, verifyEmail } from "../../api/auth";
import { useAction } from "../../hooks/useAction";
import { Field } from "../common/Field";
import { Notice } from "../common/Notice";

export function EmailVerification({ onVerified }: { onVerified: () => void }) {
  const [code, setCode] = useState("");
  const action = useAction();

  function verify(event: FormEvent) {
    event.preventDefault();
    action.run(async () => {
      await verifyEmail(code);
      onVerified();
    });
  }

  return (
    <section className="card stack">
      <h2>Verify your email</h2>
      <p>Email alerts are only sent to a verified address.</p>
      <Notice error={action.error} message={action.message} />
      <button type="button" disabled={action.busy}
        onClick={() => action.run(async () => (await sendEmailCode()).message)}>
        Send me a code
      </button>
      <form className="row" onSubmit={verify}>
        <Field label="Code" inputMode="numeric" required value={code}
          onChange={(event) => setCode(event.target.value)} />
        <button type="submit" className="button-primary" disabled={action.busy}>
          Verify
        </button>
      </form>
    </section>
  );
}
