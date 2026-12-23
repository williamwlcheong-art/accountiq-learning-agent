export default function ForgotPasswordLoading() {
  return (
    <main className="auth-page">
      <section className="auth-card" aria-busy="true" aria-labelledby="forgot-password-loading-title">
        <div className="auth-brand">
          <h1 id="forgot-password-loading-title">Reset your password</h1>
          <p role="status" aria-live="polite">Loading password reset options…</p>
        </div>
      </section>
    </main>
  );
}
