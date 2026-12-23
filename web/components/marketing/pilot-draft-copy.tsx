"use client";

import { useRef, useState } from "react";

export function PilotDraftCopy({ href }: { href: string }) {
  const [message, setMessage] = useState("");
  const [showDraft, setShowDraft] = useState(false);
  const draftRef = useRef<HTMLTextAreaElement>(null);
  const [address, query = ""] = href.slice("mailto:".length).split("?");
  const fields = new URLSearchParams(query);
  const draft = `To: ${address}\nSubject: ${fields.get("subject") ?? ""}\n\n${fields.get("body") ?? ""}`;

  async function copyDraft() {
    setShowDraft(true);
    try {
      await navigator.clipboard.writeText(draft);
      setMessage("Enquiry draft copied. Paste it into your email service when ready.");
    } catch {
      setMessage("Select and copy the draft below into your email service.");
      requestAnimationFrame(() => {
        draftRef.current?.focus();
        draftRef.current?.select();
      });
    }
  }

  return (
    <div className="pilot-draft-copy">
      <small>Using webmail or another email service? Copy the draft to paste there.</small>
      <button type="button" className="button button-secondary" onClick={() => void copyDraft()}>
        Copy enquiry draft
      </button>
      <p role="status">{message}</p>
      {showDraft ? (
        <label>
          Enquiry draft
          <textarea ref={draftRef} readOnly value={draft} rows={12} />
        </label>
      ) : null}
    </div>
  );
}
