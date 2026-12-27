import { useState } from "react";
import { Link, useLocation } from "react-router-dom";

import { login } from "../api/auth";
import { useAuth } from "../auth/AuthContext";
import { AuthForm } from "../components/auth/AuthForm";
import { Field } from "../components/common/Field";
import { useAction } from "../hooks/useAction";

export function LoginPage() {
  const { signIn } = useAuth();
  const registered = (useLocation().state as { email?: string } | null)?.email;
  const [email, setEmail] = useState(registered ?? "");
  const [password, setPassword] = useState("");
  const action = useAction();

  return (
    <AuthForm
      title="Log in"
      submitLabel="Log in"
      action={action}
      notice={registered ? "Account created. You can log in now." : null}
      onSubmit={() => action.run(async () => signIn(await login(email, password)))}
      footer={
        <>
          New here? <Link to="/signup">Create an account</Link>
        </>
      }
    >
      <Field label="Email" type="email" autoComplete="email" required value={email}
        onChange={(event) => setEmail(event.target.value)} />
      <Field label="Password" type="password" autoComplete="current-password" required
        value={password} onChange={(event) => setPassword(event.target.value)} />
    </AuthForm>
  );
}
