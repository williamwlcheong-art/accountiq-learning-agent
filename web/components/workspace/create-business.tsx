"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { postJson } from "@/lib/api-client";

type CreatedBusiness = { company_id: number; business_name: string; created: boolean };

export function CreateBusiness({ onClose, onOpen }: { onClose: () => void; onOpen: (id: number) => void }) {
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [existing, setExisting] = useState<CreatedBusiness | null>(null);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => { input.current?.focus(); }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!name.trim() || busy) return;
    setBusy(true); setError(""); setExisting(null);
    try {
      const result = await postJson<CreatedBusiness>("/wizard/company", { name: name.trim() });
      if (result.created) onOpen(result.company_id);
      else setExisting(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add the business. Please try again.");
    } finally { setBusy(false); }
  }

  return <section className="panel" aria-labelledby="create-business-title">
    <h2 id="create-business-title">Add a business profile</h2>
    <p>Start a workspace for your business or a client. You can add financial statements later.</p>
    <form onSubmit={(event) => void submit(event)}>
      <label htmlFor="new-business-name">Business or client name</label>
      <input ref={input} id="new-business-name" required maxLength={180} value={name}
        onChange={(event) => { setName(event.target.value); setExisting(null); setError(""); }} />
      {error && <p className="alert alert-error" role="alert">{error}</p>}
      {existing && <p className="alert alert-info" role="status">
        A business named {existing.business_name} already exists in this account.{" "}
        <Link href={`/workspace/${existing.company_id}/profile`}>Open its profile</Link>
      </p>}
      <div className="wizard-delivery-actions">
        <button className="button button-primary" type="submit" disabled={busy || !name.trim()}>
          {busy ? "Adding business…" : "Create business profile"}
        </button>
        <button className="button button-secondary" type="button" disabled={busy} onClick={() => {
          if (!name || window.confirm("Discard this business name?")) onClose();
        }}>Cancel</button>
      </div>
    </form>
  </section>;
}
