import type { Metadata } from "next";
import Link from "next/link";

import { PasswordResetRequestForm } from "@/components/auth/password-reset-forms";
import { serverApiFetch } from "@/lib/server-api";

export const metadata: Metadata = { title: "Reset your AccountIQ password" };

export default async function ForgotPasswordPage() {
  const config = await serverApiFetch<{ password_reset_available: boolean }>("/auth/config")
    .catch(() => ({ password_reset_available: false }));

  return <main className="auth-page">
    <section className="auth-card" aria-labelledby="forgot-password-title">
      <div className="auth-brand">
        <h1 id="forgot-password-title">Reset your password</h1>
        <p>Enter the email address on your AccountIQ account.</p>
      </div>
      {config.password_reset_available ? <PasswordResetRequestForm /> : <>
        <p className="alert alert-warning" role="status">Password reset email is not configured. Contact the AccountIQ operator for help.</p>
        <p className="field-note" style={{ textAlign: "center" }}><Link href="/pilot">Review the private pilot proposal</Link></p>
      </>}
      <p className="field-note" style={{ marginTop: 22, textAlign: "center" }}><Link href="/">Back to the AccountIQ website</Link></p>
    </section>
  </main>;
}
