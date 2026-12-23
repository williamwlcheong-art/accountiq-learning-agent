"use client";

import { useState } from "react";

import { apiFetch } from "@/lib/api-client";

type Profile = {
  version: number; sector: string; description: string; products_services: string;
  market_position: string; management_overview: string;
};

const fields = [
  ["sector", "Industry"], ["description", "Business overview"], ["products_services", "Products and services"],
  ["market_position", "Market position"], ["management_overview", "Management team"],
] as const;

export function ProfileContextPicker({ companyId, value, onChange }: {
  companyId: number;
  value: string;
  onChange: (value: string) => void;
}) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function load() {
    setLoading(true); setError(""); setNotice("");
    try {
      setProfile(await apiFetch<Profile>(`/wizard/company/${companyId}/business-profile`));
      setSelected([]);
    } catch {
      setProfile(null);
      setError("Could not load the saved profile. You can enter context below.");
    } finally { setLoading(false); }
  }

  function copy() {
    if (!profile) return;
    setError(""); setNotice("");
    const lines = fields.filter(([key]) => selected.includes(key) && profile[key].trim())
      .map(([key, label]) => `${label}: ${profile[key]}`);
    if (!lines.length) return;
    const block = `Saved business profile (version ${profile.version}):\n${lines.join("\n")}`;
    if (value.includes(block)) { setNotice("These details are already in the report context."); return; }
    const next = [value.trim(), block].filter(Boolean).join("\n\n");
    if (next.length > 1200) {
      setError("Selected details exceed the 1,200-character limit. Select fewer details or edit the context first.");
      return;
    }
    onChange(next);
    setNotice("Details copied. Edit the context below to confirm it applies to this report.");
  }

  return <div className="valuation-wide-field">
    <button type="button" className="button button-secondary" disabled={loading} onClick={() => void load()}>
      {loading ? "Loading profile…" : profile ? "Refresh saved profile" : "Review saved business profile"}
    </button>
    {profile && <fieldset>
      <legend>Select relevant profile details</legend>
      <p>Review the saved information for this report. Select only details you want included.</p>
      {fields.map(([key, label]) => profile[key] ? <label key={key} style={{ display: "block", marginBottom: ".75rem" }}>
        <input type="checkbox" checked={selected.includes(key)} onChange={(event) => {
          const checked = event.target.checked;
          setSelected((current) => checked ? [...current, key] : current.filter((item) => item !== key));
        }} /> {label}
        <span className="field-hint" style={{ display: "block", whiteSpace: "pre-wrap" }}>{profile[key]}</span>
      </label> : null)}
      {!fields.some(([key]) => profile[key]) && <p>No business details have been saved yet.</p>}
      <button type="button" className="button button-secondary" disabled={!selected.length} onClick={copy}>
        Copy selected details
      </button>
    </fieldset>}
    {error && <p role="alert" className="alert alert-error">{error}</p>}
    {notice && <p role="status">{notice}</p>}
    <label htmlFor="reviewed-business-profile">Reviewed business context <span className="optional-label">Optional</span></label>
    <textarea id="reviewed-business-profile" name="reviewed_business_profile" rows={5} maxLength={1200}
      value={value} onChange={(event) => { onChange(event.target.value); setNotice(""); }} />
    <span className="field-hint">Included in this report as user-supplied context. It does not change the financial model.</span>
  </div>;
}
