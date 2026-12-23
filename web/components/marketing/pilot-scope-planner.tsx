"use client";

import { useState } from "react";
import { PilotDraftCopy } from "@/components/marketing/pilot-draft-copy";
import { formatPrice, valuationTiers } from "@/lib/report-pricing";

const roles = ["Business owner", "Adviser", "Other representative"] as const;
const purposes = ["Understand business value", "Prepare for a future sale", "Review exit readiness", "Other valuation discussion"] as const;
const records = ["Two or three years of accounts available", "One year available", "Accounts still being gathered", "Unsure what is available"] as const;
const sizes = ["Under NZ$2m", "NZ$2m–$10m", "Over NZ$10m", "Prefer to discuss"] as const;
const scopeTypes = ["One operating business", "Multiple entities or a group", "Specialist or urgent circumstances", "Unsure"] as const;

export function PilotScopePlanner({ enquiryHref }: { enquiryHref: string | null }) {
  const [role, setRole] = useState("");
  const [purpose, setPurpose] = useState("");
  const [recordsAvailable, setRecordsAvailable] = useState("");
  const [size, setSize] = useState("");
  const [scopeType, setScopeType] = useState("");
  const [prepared, setPrepared] = useState(false);
  const tier = size === sizes[0] ? valuationTiers[0] : size === sizes[1] ? valuationTiers[1]
    : size === sizes[2] ? valuationTiers[2] : null;
  const scopeNeedsReview = scopeType !== scopeTypes[0] || recordsAvailable !== records[0];
  const preparation = [
    recordsAvailable === records[0]
      ? "Confirm the accounts cover the same business and note any recent changes."
      : "Discuss which years and supporting schedules are available. Missing periods may limit the review.",
    purpose === "Prepare for a future sale" || purpose === "Review exit readiness"
      ? "Prepare to discuss your timing, owner involvement and any evidence gaps."
      : "Prepare to discuss the purpose of the estimate and which assumptions matter most.",
    role === "Adviser"
      ? "Confirm your authority to discuss the client’s business and the intended report recipient."
      : "Confirm who can authorise the review and who will receive the findings.",
    scopeType === scopeTypes[1] ? "Discuss which entities and intercompany balances are in scope before agreeing a fee."
      : scopeType === scopeTypes[2] ? "Confirm whether a suitably qualified reviewer can cover the circumstances. A separate specialist engagement may be needed."
        : scopeType === scopeTypes[3] ? "Clarify the business structure and any specialist requirements during the scope discussion."
          : "Confirm the review covers one operating business and identify any related entities.",
    "Wait for agreed engagement terms and secure intake instructions before sharing records.",
  ];
  const body = [
    "Hello AccountIQ,",
    "",
    "I'd like to discuss the private valuation pilot.",
    `My role: ${role}`,
    `Purpose: ${purpose}`,
    `Accounts available: ${recordsAvailable}`,
    `Annual turnover band: ${size || "Prefer to discuss"}`,
    `Business scope: ${scopeType || "Unsure"}`,
    "",
    "This is a scope enquiry only. I will wait for agreed secure intake instructions and engagement terms before sharing records.",
    "",
    "Thanks,",
  ].join("\n");
  const draftHref = enquiryHref
    ? `${enquiryHref.split("?")[0]}?subject=AccountIQ%20private%20valuation%20pilot%20enquiry&body=${encodeURIComponent(body)}`
    : null;

  function downloadSummary() {
    const url = URL.createObjectURL(new Blob([body], { type: "text/plain;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "accountiq-pilot-scope-enquiry.txt";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <section className="panel" aria-labelledby="pilot-scope-title">
    <h2 id="pilot-scope-title">Prepare a scope discussion</h2>
    <p>Choose a few general details to prepare an enquiry. Keep names, financial figures and client records out of this draft. Nothing is sent when you prepare it.</p>
    <form onSubmit={(event) => { event.preventDefault(); setPrepared(true); }}
      onChange={() => setPrepared(false)}>
      <div className="pilot-scope-fields">
        <label>Your role
          <select required value={role} onChange={(event) => setRole(event.target.value)}>
            <option value="">Choose a role</option>
            {roles.map((value) => <option key={value}>{value}</option>)}
          </select>
        </label>
        <label>Purpose of the review
          <select required value={purpose} onChange={(event) => setPurpose(event.target.value)}>
            <option value="">Choose a purpose</option>
            {purposes.map((value) => <option key={value}>{value}</option>)}
          </select>
        </label>
        <label>Financial statements available
          <select required value={recordsAvailable} onChange={(event) => setRecordsAvailable(event.target.value)}>
            <option value="">Choose availability</option>
            {records.map((value) => <option key={value}>{value}</option>)}
          </select>
        </label>
        <label>Annual turnover band (optional)
          <select value={size} onChange={(event) => setSize(event.target.value)}>
            <option value="">Prefer to discuss</option>
            {sizes.filter((value) => value !== "Prefer to discuss").map((value) => <option key={value}>{value}</option>)}
          </select>
        </label>
        <label>Business scope
          <select required value={scopeType} onChange={(event) => setScopeType(event.target.value)}>
            <option value="">Choose a scope</option>
            {scopeTypes.map((value) => <option key={value}>{value}</option>)}
          </select>
        </label>
      </div>
      <button className="button button-primary" type="submit">Prepare scope draft</button>
    </form>
    {prepared && <div className="pilot-scope-result">
      <h3>What to discuss next</h3>
      <p>{scopeNeedsReview
        ? "Suitability and the fee need a separate discussion because the scope or records are still uncertain. No engagement or price is agreed."
        : tier
        ? `Proposed fee ${tier.from ? "from " : ""}NZ$${formatPrice(tier.price)} excluding GST where applicable. Scope, total and timing still need agreement.`
        : "The proposed fee band will be discussed during scoping."}</p>
      <ul>{preparation.map((item) => <li key={item}>{item}</li>)}</ul>
      <h3>Your scope draft</h3>
      <p role="status">Draft ready on this page. No enquiry has been sent.</p>
      <label>Scope enquiry text
        <textarea readOnly value={body} rows={12} />
      </label>
      <div className="alert-actions">
        <button type="button" className="button button-secondary" onClick={downloadSummary}>Download draft text</button>
        {draftHref && <a className="button button-primary" href={draftHref}>Open prepared email draft</a>}
      </div>
      {draftHref ? <PilotDraftCopy href={draftHref} /> :
        <p className="field-hint">No enquiry address is available here. Keep the draft for a scope conversation once a contact is provided.</p>}
    </div>}
  </section>;
}
