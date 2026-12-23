"use client";

import { FormEvent, useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { ApiError, postForm } from "@/lib/api-client";

const subscribeToHydration = () => () => {};
const getClientHydrationSnapshot = () => true;
const getServerHydrationSnapshot = () => false;

type Mode = "login" | "register";

export function AuthCard({ operatorOnly = false, registrationAvailable = false, passwordResetAvailable = false, startRegistration = false }: {
  operatorOnly?: boolean;
  registrationAvailable?: boolean;
  passwordResetAvailable?: boolean;
  startRegistration?: boolean;
}) {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>(startRegistration && registrationAvailable && !operatorOnly ? "register" : "login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const hydrated = useSyncExternalStore(
    subscribeToHydration,
    getClientHydrationSnapshot,
    getServerHydrationSnapshot,
  );

  function switchMode(nextMode: Mode) {
    setMode(nextMode);
    setError("");
    setPassword("");
    setConfirm("");
    if (startRegistration && nextMode === "login") router.replace("/login", { scroll: false });
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    const normalizedEmail = email.trim().toLowerCase();
    if (!normalizedEmail || !password) {
      setError("Email and password are required.");
      return;
    }

    if (mode === "register") {
      if (password.length < 8) {
        setError("Password must be at least 8 characters.");
        return;
      }
      if (password !== confirm) {
        setError("Passwords do not match.");
        return;
      }
    }

    const formData = new FormData();
    formData.append("email", normalizedEmail);
    formData.append("password", password);

    setLoading(true);
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 15_000);
    try {
      await postForm(`/auth/${mode}`, formData, controller.signal);
      // Start a fresh document with the new session cookie. A client transition
      // can stall while loading the workspace bundle after authentication.
      window.location.replace("/workspace");
    } catch (err) {
      if (controller.signal.aborted) {
        setError(mode === "register"
          ? "Account creation is taking longer than expected. Try signing in first to check whether your account was created."
          : "Sign-in is taking longer than expected. Check your connection and try again.");
      } else if (err instanceof ApiError && err.status === 409) {
        setError("An account with this email already exists.");
      } else if (err instanceof ApiError && err.status === 401) {
        setError("Incorrect email or password.");
      } else if (err instanceof ApiError && err.status === 429) {
        setError("Too many sign-in attempts. Wait before trying again. If this continues, contact your pilot operator.");
      } else if (mode === "register" && err instanceof ApiError && err.status >= 500) {
        setError("We couldn't confirm whether your account was created. Try signing in first, or try creating the account again if you cannot sign in.");
      } else if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Authentication failed. Please try again.");
      }
    } finally {
      window.clearTimeout(timeout);
      setLoading(false);
    }
  }

  const isRegister = mode === "register";

  return (
    <section className="auth-card" aria-label="AccountIQ authentication">
      <div className="auth-brand">
        <h1>AccountIQ</h1>
        <p>Financial Intelligence Platform</p>
        {operatorOnly && <p>Private pilot · Operator sign-in only. Customer registration is closed.</p>}
        {operatorOnly && (
          <p className="field-note">
            Business owners and advisers can <Link href="/pilot">review the private pilot proposal</Link> before asking about access.
          </p>
        )}
      </div>

      {error ? (
        <div role="alert" className="alert alert-error">
          {error}
        </div>
      ) : null}

      <form onSubmit={submit} className="auth-form" aria-busy={!hydrated || loading}>
        {!hydrated ? <div className="field-note" role="status">
          <p>Preparing secure account access…</p>
          <p>If this takes more than a few seconds, <a href="/login">reload the sign-in page</a>.</p>
        </div> : null}
        <label htmlFor="auth-email">Email address</label>
        <input
          id="auth-email"
          type="email"
          maxLength={320}
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          autoComplete="username"
          required
          disabled={!hydrated || loading}
        />

        <label htmlFor="auth-password">Password</label>
        <input
          id="auth-password"
          type="password"
          maxLength={1024}
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          autoComplete={isRegister ? "new-password" : "current-password"}
          required
          disabled={!hydrated || loading}
        />

        {isRegister ? (
          <>
            <label htmlFor="auth-confirm">Confirm password</label>
            <input
              id="auth-confirm"
              type="password"
              maxLength={1024}
              value={confirm}
              onChange={(event) => setConfirm(event.target.value)}
              autoComplete="new-password"
              required
              disabled={!hydrated || loading}
            />
            <p className="field-note">Minimum 8 characters</p>
          </>
        ) : null}

        <button type="submit" className="button button-primary" disabled={!hydrated || loading}>
          {loading ? "Working..." : isRegister ? "Create account" : "Sign in"}
        </button>
      </form>

      {!isRegister && passwordResetAvailable ? (
        <p className="field-note auth-recovery-link">
          <Link href="/forgot-password">Forgot your password?</Link>
        </p>
      ) : null}

      {!operatorOnly && registrationAvailable && (isRegister ? (
        <button type="button" className="button button-link" disabled={!hydrated || loading} onClick={() => switchMode("login")}>
          Sign in instead
        </button>
      ) : (
        <button type="button" className="button button-link" disabled={!hydrated || loading} onClick={() => switchMode("register")}>
          Create account
        </button>
      ))}
      {!operatorOnly && !registrationAvailable ? (
        <p className="field-note" role="status" style={{ marginTop: 18, textAlign: "center" }}>
          New account creation is not open yet. Existing users can still sign in; new access follows an agreed engagement.
        </p>
      ) : null}
      <p className="field-note" style={{ marginTop: 22, textAlign: "center" }}><Link href="/">Back to the AccountIQ website</Link></p>
    </section>
  );
}
