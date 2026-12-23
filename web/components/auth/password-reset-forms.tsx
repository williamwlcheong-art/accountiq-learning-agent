"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";

import { postForm } from "@/lib/api-client";

export function PasswordResetRequestForm() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    setError("");
    setLoading(true);
    try {
      const data = new FormData();
      data.append("email", email.trim().toLowerCase());
      const response = await postForm<{ message: string }>("/auth/password-reset/request", data);
      setMessage(response.message);
      setEmail("");
    } catch {
      setError("We could not start the password reset. Please try again in a moment.");
    } finally {
      setLoading(false);
    }
  }

  return <>
    {message ? <p className="alert alert-info" role="status">{message}</p> : null}
    {error ? <p className="alert alert-error" role="alert">{error}</p> : null}
    <form onSubmit={submit} className="auth-form">
      <label htmlFor="reset-email">Email address</label>
      <input
        id="reset-email"
        type="email"
        autoComplete="username"
        required
        maxLength={320}
        value={email}
        onChange={(event) => setEmail(event.target.value)}
      />
      <button className="button button-primary" type="submit" disabled={loading}>
        {loading ? "Sending request…" : "Send reset link"}
      </button>
    </form>
    <p className="field-note" style={{ textAlign: "center" }}><Link href="/login">Back to sign in</Link></p>
  </>;
}

export function PasswordResetConfirmForm() {
  const [token, setToken] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [complete, setComplete] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const fragment = new URLSearchParams(window.location.hash.slice(1));
    const resetToken = token || fragment.get("token") || "";
    if (!resetToken) {
      setError("This reset link is missing or expired. Request a new one to continue.");
      return;
    }
    if (password !== confirm) {
      setError("The passwords do not match.");
      return;
    }

    setToken(resetToken);
    if (fragment.has("token")) window.history.replaceState(null, "", window.location.pathname);
    setLoading(true);
    try {
      const data = new FormData();
      data.append("token", resetToken);
      data.append("new_password", password);
      await postForm<{ ok: boolean }>("/auth/password-reset/confirm", data);
      setToken("");
      setPassword("");
      setConfirm("");
      setComplete(true);
    } catch {
      setError("This reset link is invalid or expired. Request a new one to continue.");
    } finally {
      setLoading(false);
    }
  }

  if (complete) {
    return <>
      <p className="alert alert-info" role="status">Your password has been changed. Sign in with your new password.</p>
      <p className="field-note" style={{ textAlign: "center" }}><Link className="button button-primary" href="/login">Go to sign in</Link></p>
    </>;
  }

  return <>
    {error ? <p className="alert alert-error" role="alert">{error}</p> : null}
    <form onSubmit={submit} className="auth-form">
      <label htmlFor="reset-new-password">New password</label>
      <input
        id="reset-new-password"
        type="password"
        autoComplete="new-password"
        minLength={8}
        maxLength={1024}
        required
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      <p className="field-note">Use at least 8 characters.</p>
      <label htmlFor="reset-confirm-password">Confirm new password</label>
      <input
        id="reset-confirm-password"
        type="password"
        autoComplete="new-password"
        minLength={8}
        maxLength={1024}
        required
        value={confirm}
        onChange={(event) => setConfirm(event.target.value)}
      />
      <button className="button button-primary" type="submit" disabled={loading}>
        {loading ? "Updating password…" : "Set new password"}
      </button>
    </form>
    <p className="field-note" style={{ textAlign: "center" }}><Link href="/login">Back to sign in</Link></p>
  </>;
}
