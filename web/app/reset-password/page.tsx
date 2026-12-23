import type { Metadata } from "next";
import Link from "next/link";

import { PasswordResetConfirmForm } from "@/components/auth/password-reset-forms";

export const metadata: Metadata = {
  title: "Set a new AccountIQ password",
  referrer: "no-referrer",
};

export default function ResetPasswordPage() {
  return <main className="auth-page">
    <section className="auth-card" aria-labelledby="reset-password-title">
      <div className="auth-brand">
        <h1 id="reset-password-title">Choose a new password</h1>
        <p>Set a password you have not used for another account.</p>
      </div>
      <PasswordResetConfirmForm />
      <p className="field-note" style={{ marginTop: 22, textAlign: "center" }}><Link href="/">Back to the AccountIQ website</Link></p>
    </section>
  </main>;
}
