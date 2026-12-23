import Link from "next/link";

export function PilotConfigUnavailable({ retryPath }: { retryPath: "/wizard" | "/workspace" }) {
  return (
    <main id="main-content" className="shell">
      <section className="panel" aria-labelledby="access-unavailable">
        <h1 id="access-unavailable">Workspace access temporarily unavailable</h1>
        <p>We couldn’t verify the current pilot access settings. No documents can be submitted from this screen.</p>
        <div className="wizard-delivery-actions">
          <Link className="button button-primary" href={retryPath}>Try again</Link>
          <Link className="button button-secondary" href="/pilot">Review the pilot proposal</Link>
        </div>
      </section>
    </main>
  );
}
