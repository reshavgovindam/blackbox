"use client";

import { useActionState } from "react";
import { authenticate, type AuthState } from "./actions";

const initial: AuthState = {};

export default function AuthForm({ registration }: { registration: boolean }) {
  const [state, action, pending] = useActionState(authenticate, initial);

  return (
    <form action={action} className="identity-form">
      <input type="hidden" name="mode" value={registration ? "register" : "login"} />
      {registration && (
        <label>
          Workspace name
          <input name="workspace" maxLength={128} required disabled={pending} />
        </label>
      )}
      <label>
        Email
        <input
          type="email" name="email" autoComplete="email" maxLength={254}
          required disabled={pending}
        />
      </label>
      <label>
        Password
        <input
          type="password" name="password"
          autoComplete={registration ? "new-password" : "current-password"}
          minLength={12} maxLength={128} required disabled={pending}
        />
      </label>
      {state.error && <p className="identity-error" role="alert">{state.error}</p>}
      <button className="experiment-submit" disabled={pending}>
        {pending ? "Authenticating…" : registration ? "Create workspace" : "Sign in"}
      </button>
    </form>
  );
}
