"use client";

import { useState } from "react";

import { apiFetch } from "@/lib/api-client";
import type { NormalisationRow } from "@/components/wizard/intake-form";

type Note = { label: string; amount: number; currency: string; period: string; rationale: string };
type Profile = { version: number; adjustment_notes: Note[] };

export function ProfileAdjustmentNotes({ companyId, rows, onAdd }: {
  companyId: number;
  rows: NormalisationRow[];
  onAdd: (row: NormalisationRow) => void;
}) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [confirmed, setConfirmed] = useState<number[]>([]);

  async function load() {
    setLoading(true);
    setError("");
    try {
      setProfile(await apiFetch<Profile>(`/wizard/company/${companyId}/business-profile`));
      setConfirmed([]);
    } catch {
      setProfile(null);
      setConfirmed([]);
      setError("Saved profile notes could not be loaded. You can still add an adjustment manually.");
    } finally { setLoading(false); }
  }

  return <section aria-label="Saved business profile notes">
    <button type="button" className="button button-secondary" disabled={loading} onClick={() => void load()}>
      {loading ? "Loading profile notes…" : profile ? "Refresh saved profile notes" : "Review saved profile notes"}
    </button>
    {error && <p className="alert alert-error" role="alert">{error}</p>}
    {profile && <div>
      <p>Check each note against the selected accounts. Confirm its period, currency and evidence before adding it to this valuation draft.</p>
      {!profile.adjustment_notes.length && <p>No adjustment notes are saved in this business profile.</p>}
      {profile.adjustment_notes.map((note, index) => {
        const id = `profile-${profile.version}-${index}`;
        const rationale = `${note.period} · ${note.currency}. ${note.rationale}`;
        const supportedCurrency = note.currency === "NZD";
        const supported = supportedCurrency && Number.isFinite(note.amount) && note.amount !== 0
          && note.label.length <= 120 && rationale.length <= 300;
        const added = rows.some((row) => row.id === id || (
          row.label === note.label && Number(row.amount) === note.amount && row.rationale === rationale
        ));
        return <fieldset key={id} style={{ marginTop: "1rem" }}>
          <legend>{note.label}</legend>
          <p>{note.currency} {note.amount.toLocaleString("en-NZ", { maximumSignificantDigits: 21 })} · {note.period}</p>
          <p>{note.rationale}</p>
          {!supportedCurrency && <p>This valuation uses NZD accounts. Convert and verify the amount in NZD before entering it manually, with the exchange-rate source and date in the rationale.</p>}
          {supportedCurrency && !supported && <p>This note cannot be added directly. Enter a non-zero amount and a shorter label and rationale manually.</p>}
          {supported && <label>
            <input type="checkbox" checked={confirmed.includes(index)} disabled={added}
              onChange={(event) => setConfirmed((current) => event.target.checked
                ? [...current, index] : current.filter((item) => item !== index))} />
            I checked that this period, currency and evidence apply to the selected accounts.
          </label>}
          <button type="button" className="button button-secondary"
            disabled={!supported || !confirmed.includes(index) || added || rows.length >= 50}
            onClick={() => onAdd({ id, label: note.label, amount: String(note.amount), rationale })}>
            {added ? "Added to draft" : "Add to valuation draft"}
          </button>
        </fieldset>;
      })}
    </div>}
  </section>;
}
