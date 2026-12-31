import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { register } from "../api/auth";
import { AuthForm } from "../components/auth/AuthForm";
import { Field } from "../components/common/Field";
import { useAction } from "../hooks/useAction";

export function SignUpPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: "", email: "", password: "", confirm: "" });
  const action = useAction();
  const set = (name: keyof typeof form) => (event: { target: { value: string } }) =>
    setForm((current) => ({ ...current, [name]: event.target.value }));

  function createAccount() {
    action.run(async () => {
      if (form.password !== form.confirm) throw new Error("Passwords do not match.");
      await register(form.username, form.email, form.password);
      navigate("/login", { state: { email: form.email } });
    });
  }

  return (
    <AuthForm
      title="Create an account"
      submitLabel="Sign up"
      action={action}
      onSubmit={createAccount}
      footer={
        <>
          Already registered? <Link to="/login">Log in</Link>
        </>
      }
    >
      <Field label="Username" autoComplete="username" required value={form.username}
        hint="3-20 letters, digits or underscores" onChange={set("username")} />
      <Field label="Email" type="email" autoComplete="email" required value={form.email}
        onChange={set("email")} />
      <Field label="Password" type="password" autoComplete="new-password" required
        hint="At least 8 characters with a letter, a digit and a symbol" value={form.password}
        onChange={set("password")} />
      <Field label="Confirm password" type="password" autoComplete="new-password" required
        value={form.confirm} onChange={set("confirm")} />
    </AuthForm>
  );
}
