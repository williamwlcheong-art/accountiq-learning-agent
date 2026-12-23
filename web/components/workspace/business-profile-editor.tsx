"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { ApiError, apiFetch } from "@/lib/api-client";

type Note = { label: string; amount: string; currency: string; period: string; rationale: string };
type Profile = {
  business_name: string; sector: string; description: string; products_services: string;
  market_position: string; management_overview: string; version: number;
  adjustment_notes: Array<Omit<Note, "amount"> & { amount: number }>;
};

const fields = [
  ["sector", "Industry or sector", "For example, commercial landscaping"],
  ["description", "Business overview", "What does the business do, and who does it serve?"],
  ["products_services", "Products and services", "Describe the main revenue streams."],
  ["market_position", "Market position", "Describe customers, competitors and any known advantages."],
  ["management_overview", "Management team", "Describe key roles, experience and succession considerations."],
] as const;

function toEditable(profile: Profile) {
  return { ...profile, adjustment_notes: profile.adjustment_notes.map((note) => ({ ...note, amount: String(note.amount) })) };
}

export function BusinessProfileEditor({ companyId }: { companyId: number }) {
  const [profile, setProfile] = useState<ReturnType<typeof toEditable> | null>(null);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [conflict, setConflict] = useState(false);
  const path = `/wizard/company/${companyId}/business-profile`;

  const load = useCallback(async () => {
    setBusy(true); setError(""); setMessage("");
    try {
      const saved = await apiFetch<Profile>(path);
      setProfile(toEditable(saved)); setDirty(false); setConflict(false);
    } catch (err) {
      setError(err instanceof ApiError && err.status === 404
        ? "This business could not be found in your workspace."
        : err instanceof Error ? err.message : "Could not load the profile.");
    } finally { setBusy(false); }
  }, [path]);

  useEffect(() => {
    let active = true;
    void apiFetch<Profile>(path).then((saved) => {
      if (active) setProfile(toEditable(saved));
    }).catch((err: unknown) => {
      if (active) setError(err instanceof ApiError && err.status === 404
        ? "This business could not be found in your workspace."
        : err instanceof Error ? err.message : "Could not load the profile.");
    }).finally(() => { if (active) setBusy(false); });
    return () => { active = false; };
  }, [path]);
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ""; };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  function changed() { setDirty(true); setMessage(""); }
  function updateNote(index: number, key: keyof Note, value: string) {
    setProfile((current) => current && ({ ...current, adjustment_notes: current.adjustment_notes.map(
      (note, i) => i === index ? { ...note, [key]: value } : note
    ) }));
    changed();
  }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!profile || busy) return;
    if (profile.adjustment_notes.some((note) => !note.amount.trim() || !Number.isFinite(Number(note.amount)))) {
      setError("Enter a valid signed amount for every adjustment note."); return;
    }
    setBusy(true); setError(""); setMessage("");
    try {
      const saved = await apiFetch<Profile>(path, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          expected_version: profile.version, sector: profile.sector, description: profile.description,
          products_services: profile.products_services, market_position: profile.market_position,
          management_overview: profile.management_overview,
          adjustment_notes: profile.adjustment_notes.map((note) => ({ ...note, amount: Number(note.amount) })),
        }),
      });
      setProfile(toEditable(saved)); setDirty(false); setConflict(false); setMessage("Business profile saved.");
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) setConflict(true);
      setError(err instanceof Error ? err.message : "Could not save the profile.");
    } finally { setBusy(false); }
  }
  function reload() {
    if (!dirty || window.confirm("Discard your unsaved changes and reload the saved profile?")) void load();
  }

  return <section className="panel" style={{ marginTop: "1rem" }}>
    <h1>{profile ? `${profile.business_name} business profile` : "Business profile"}</h1>
    <p>Keep business context available for your workspace. Adjustment notes are proposals for review and do not change report calculations.</p>
    {error && <p className="alert alert-error" role="alert">{error}</p>}
    {message && <p className="alert alert-info" role="status">{message}</p>}
    {!profile ? <div>{busy ? <p role="status">Loading profile…</p> : <button className="button" onClick={reload}>Try again</button>}</div> :
      <form onSubmit={(event) => void save(event)}>
        <fieldset disabled={busy} style={{ border: 0, padding: 0, margin: 0 }}>
          <legend>Business information</legend>
          {fields.map(([key, label, hint]) => <div key={key} style={{ marginBottom: "1rem" }}>
            <label htmlFor={key}>{label}</label>
            <p id={`${key}-hint`}>{hint}</p>
            {key === "sector" ? <input id={key} aria-describedby={`${key}-hint`} maxLength={180} value={profile[key]}
              onChange={(e) => { setProfile({ ...profile, [key]: e.target.value }); changed(); }} /> :
              <textarea id={key} aria-describedby={`${key}-hint`} maxLength={4000} rows={3} value={profile[key]}
                onChange={(e) => { setProfile({ ...profile, [key]: e.target.value }); changed(); }} />}
          </div>)}
          <h2>Proposed EBITDA adjustments</h2>
          <p>Record supporting reasons and the relevant period. Positive amounts increase EBITDA and negative amounts decrease it. These notes require separate confirmation in the report process.</p>
          {profile.adjustment_notes.map((note, index) => <fieldset key={index} style={{ marginBottom: "1rem" }}>
            <legend>Adjustment {index + 1}</legend>
            {([["label", "Description"], ["amount", "Signed amount"], ["currency", "Currency code"],
              ["period", "Financial period"], ["rationale", "Reason and evidence"]] as const).map(([key, label]) =>
              <div key={key} style={{ marginBottom: ".5rem" }}>
                <label htmlFor={`note-${index}-${key}`}>{label}</label>
                <input id={`note-${index}-${key}`} required value={note[key]}
                  type={key === "amount" ? "number" : "text"} step={key === "amount" ? "any" : undefined}
                  min={key === "amount" ? -1e15 : undefined} max={key === "amount" ? 1e15 : undefined}
                  pattern={key === "currency" ? "[A-Z]{3}" : undefined}
                  maxLength={key === "rationale" ? 2000 : key === "period" ? 80 : key === "currency" ? 3 : 160}
                  onChange={(e) => updateNote(index, key, e.target.value)} />
              </div>)}
            <button type="button" className="button button-secondary" onClick={() => {
              setProfile({ ...profile, adjustment_notes: profile.adjustment_notes.filter((_, i) => i !== index) }); changed();
            }}>Remove note</button>
          </fieldset>)}
          <button type="button" className="button button-secondary" disabled={profile.adjustment_notes.length >= 20} onClick={() => {
            setProfile({ ...profile, adjustment_notes: [...profile.adjustment_notes, {
              label: "", amount: "", currency: "NZD", period: "", rationale: "",
            }] }); changed();
          }}>Add adjustment note</button>
          <div className="wizard-delivery-actions" style={{ marginTop: "1rem" }}>
            <button className="button button-primary" type="submit" disabled={!dirty || conflict}>{busy ? "Saving…" : "Save profile"}</button>
            <button className="button button-secondary" type="button" onClick={reload}>Reload saved profile</button>
          </div>
        </fieldset>
      </form>}
    <p><Link href="/workspace" onClick={(event) => {
      if (dirty && !window.confirm("Leave without saving your changes?")) event.preventDefault();
    }}>Back to businesses &amp; clients</Link></p>
  </section>;
}
