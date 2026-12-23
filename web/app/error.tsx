"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useTransition } from "react";

export default function AccountIQError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  return <main className="shell">
    <section className="panel" role="alert">
      <h1>AccountIQ could not load this page</h1>
      <p>The service may be temporarily unavailable. Try again to reconnect to your workspace.</p>
      <div className="alert-actions">
        <button className="button button-primary" disabled={pending} onClick={() => startTransition(() => {
          router.refresh();
          reset();
        })}>{pending ? "Trying again…" : "Try again"}</button>
        <Link className="button button-secondary" href="/">Go to homepage</Link>
      </div>
    </section>
  </main>;
}
