"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, apiFetch, postJson } from "@/lib/api-client";

type Report = { id: number; name: string; status: string; generation_mode: string; payment_status: string; delivery_status: string; delivered_at?: string };
type QueuePage = { reports: Report[]; operator_only: boolean; next_before_report_id?: number | null };
type QueueFilters = { search: string; payment: "all" | "unconfirmed" | "confirmed" | "waived" };
const emptyFilters: QueueFilters = { search: "", payment: "all" };
type Detail = {
  report: { id: number; name: string; fingerprint: string; generation_mode: string; status: string };
  review: { payment_status: string; payment_reference?: string; amount_minor?: number; review_note?: string; delivered_at?: string };
  checks: Record<string, string>;
  events: Array<{ operator_id: number; action: string; detail: string; created_at: string }>;
  delivery_status: string;
  client_summary: ClientSummary | null;
  summary_fingerprint: string | null;
  suggested_evidence?: string | null;
};
type ClientSummary = {
  purpose: string; reviewer: string; evidence: string; issues: string[];
  actions: Array<{ action: string; reason: string; owner_timing: string }>;
  conversation: string;
};
function emptySummary(): ClientSummary {
  return { purpose: "", reviewer: "", evidence: "", issues: ["", "", ""],
    actions: Array.from({ length: 3 }, () => ({ action: "", reason: "", owner_timing: "" })), conversation: "" };
}

export function PilotReview() {
  const [reports, setReports] = useState<Report[]>([]);
  const [enabled, setEnabled] = useState(false);
  const [nextCursor, setNextCursor] = useState<number | null>(null);
  const [queueLoading, setQueueLoading] = useState(true);
  const [filterInput, setFilterInput] = useState<QueueFilters>(emptyFilters);
  const [appliedFilters, setAppliedFilters] = useState<QueueFilters>(emptyFilters);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [needsRefresh, setNeedsRefresh] = useState(false);
  const [summaryConflict, setSummaryConflict] = useState<Detail | null>(null);
  const [checks, setChecks] = useState<Record<string, boolean>>({});
  const [note, setNote] = useState("");
  const [holdNote, setHoldNote] = useState("");
  const [paymentStatus, setPaymentStatus] = useState("confirmed");
  const [reference, setReference] = useState("");
  const [amount, setAmount] = useState("");
  const [paymentNote, setPaymentNote] = useState("");
  const [deliveryNote, setDeliveryNote] = useState("");
  const [summary, setSummary] = useState<ClientSummary>(emptySummary);
  const summaryDirty = JSON.stringify(summary) !== JSON.stringify(detail?.client_summary ?? emptySummary());
  const hasEdits = summaryDirty || Boolean(note || holdNote || reference || amount || paymentNote || deliveryNote)
    || paymentStatus !== "confirmed" || Object.values(checks).some(Boolean);

  useEffect(() => {
    if (!detail || !hasEdits) return;
    let approvedNavigation = false;
    let reset: ReturnType<typeof setTimeout> | undefined;
    const confirmDiscard = () => window.confirm("Discard the unsaved operator changes?");
    const warn = (event: BeforeUnloadEvent) => {
      if (!approvedNavigation) { event.preventDefault(); event.returnValue = ""; }
    };
    const navigate = (event: MouseEvent) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
      if (!(link instanceof HTMLAnchorElement) || link.target === "_blank" || link.hasAttribute("download")) return;
      const url = new URL(link.href, window.location.href);
      if (url.origin !== window.location.origin
        || (url.pathname === window.location.pathname && url.search === window.location.search)) return;
      if (!confirmDiscard()) { event.preventDefault(); event.stopPropagation(); return; }
      approvedNavigation = true;
      reset = setTimeout(() => { approvedNavigation = false; }, 2000);
    };
    const signOut = (event: Event) => { if (!confirmDiscard()) event.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    document.addEventListener("click", navigate, true);
    window.addEventListener("accountiq:before-sign-out", signOut);
    return () => {
      clearTimeout(reset);
      window.removeEventListener("beforeunload", warn);
      document.removeEventListener("click", navigate, true);
      window.removeEventListener("accountiq:before-sign-out", signOut);
    };
  }, [detail, hasEdits]);

  function canDiscardEdits() {
    return !detail || !hasEdits || window.confirm("Discard the unsaved operator changes?");
  }

  function clearOperatorEdits() {
    setChecks({}); setNote(""); setHoldNote(""); setReference(""); setAmount("");
    setPaymentNote(""); setDeliveryNote(""); setPaymentStatus("confirmed");
  }

  async function refresh(cursor: number | null = null, filters: QueueFilters = appliedFilters) {
    setQueueLoading(true);
    try {
      const query = new URLSearchParams();
      if (cursor) query.set("before_report_id", String(cursor));
      if (filters.search.trim()) query.set("search", filters.search.trim());
      if (filters.payment !== "all") query.set("payment", filters.payment);
      const data = await apiFetch<QueuePage>(`/admin/pilot/reports${query.size ? `?${query}` : ""}`);
      setReports((previous) => cursor ? [...previous, ...data.reports] : data.reports);
      if (!cursor) setAppliedFilters(filters);
      setEnabled(data.operator_only);
      setNextCursor(data.next_before_report_id ?? null);
    } finally {
      setQueueLoading(false);
    }
  }
  useEffect(() => {
    let cancelled = false;
    apiFetch<QueuePage>("/admin/pilot/reports")
      .then((data) => { if (!cancelled) {
        setReports(data.reports); setEnabled(data.operator_only); setNextCursor(data.next_before_report_id ?? null);
      } })
      .catch((err) => { if (!cancelled) setError(String(err)); })
      .finally(() => { if (!cancelled) setQueueLoading(false); });
    return () => { cancelled = true; };
  }, []);

  function adoptDetail(next: Detail) {
    if (!detail || detail.report.fingerprint !== next.report.fingerprint
      || detail.summary_fingerprint !== next.summary_fingerprint) {
      setSummary(next.client_summary ?? emptySummary());
      setChecks({});
      setDeliveryNote("");
    }
    if (detail && detail.report.fingerprint !== next.report.fingerprint) {
      clearOperatorEdits();
      setMessage("The report changed. Review the new version and complete the checks again.");
    }
    setDetail(next);
  }
  async function select(id: number) {
    if (!canDiscardEdits()) return;
    setBusy(true);
    setError(""); setMessage(""); setDetail(null); setChecks({}); setNote(""); setHoldNote("");
    setReference(""); setAmount(""); setPaymentNote(""); setDeliveryNote("");
    setPaymentStatus("confirmed");
    setSummaryConflict(null);
    setSummary(emptySummary());
    try {
      const next = await apiFetch<Detail>(`/admin/pilot/reports/${id}`);
      setDetail(next);
      setSummary(next.client_summary ?? emptySummary());
      setNeedsRefresh(false);
    }
    catch (err) { setError(String(err)); }
    finally { setBusy(false); }
  }
  async function refreshSelected() {
    if (!detail) return;
    if (!canDiscardEdits()) return;
    setBusy(true); setError("");
    try {
      const next = await apiFetch<Detail>(`/admin/pilot/reports/${detail.report.id}`);
      clearOperatorEdits();
      setSummaryConflict(null);
      setSummary(next.client_summary ?? emptySummary());
      adoptDetail(next);
      setNeedsRefresh(false);
      await refresh().catch(() => setError("The report was refreshed, but the queue could not be updated."));
    } catch {
      setError("The report could not be refreshed. Please try again before taking another action.");
    } finally { setBusy(false); }
  }
  async function action(name: string, body: unknown) {
    if (!detail || busy || needsRefresh) return;
    setBusy(true); setError(""); setMessage("");
    try {
      await postJson(`/admin/pilot/reports/${detail.report.id}/${name}`, body);
    } catch (err) {
      if (name === "client-summary" && err instanceof ApiError && err.status === 409) {
        setNeedsRefresh(true);
        try {
          const latest = await apiFetch<Detail>(`/admin/pilot/reports/${detail.report.id}`);
          if (latest.report.fingerprint === detail.report.fingerprint) {
            setSummaryConflict(latest);
            setError("Another operator saved a newer summary. Compare it with your draft before continuing.");
          } else {
            setError("The report changed. Refresh and review the current report before continuing.");
          }
        } catch {
          setError("The summary changed, but the latest version could not be loaded. Refresh the report before continuing.");
        }
        setBusy(false);
        return;
      }
      if (name === "client-summary" && err instanceof ApiError && err.status === 422) {
        setError(err.message);
        setBusy(false);
        return;
      }
      setNeedsRefresh(true);
      setError(`We couldn't confirm the action. Refresh the report before trying again. ${String(err)}`);
      setBusy(false);
      return;
    }
    try {
      const messages: Record<string, string> = {
        payment: "Payment evidence was recorded. AccountIQ did not take payment or send an email.",
        release: "This version is released for manual delivery. No email was sent.",
        delivered: "The delivery record was saved. AccountIQ did not send the report or an email.",
        hold: "The report is on hold. Future downloads are blocked; a delivered file cannot be recalled.",
        "client-summary": "Client summary saved for this report version. Preview it before release.",
      };
      setMessage(messages[name] ?? "Operator record saved.");
      if (name === "payment") { setReference(""); setAmount(""); setPaymentNote(""); setPaymentStatus("confirmed"); }
      if (name === "hold") setHoldNote("");
      if (name === "delivered") setDeliveryNote("");
      if (name === "release") setNote("");
      if (["client-summary", "release", "hold"].includes(name)) setChecks({});
      setNeedsRefresh(true);
      try {
        adoptDetail(await apiFetch<Detail>(`/admin/pilot/reports/${detail.report.id}`));
        setNeedsRefresh(false);
      } catch {
        setError("The action was saved, but the report could not be refreshed.");
        return;
      }
      await refresh().catch(() => setError("The action was saved, but the queue could not be refreshed."));
    }
    finally { setBusy(false); }
  }
  const summaryRequirements = [
    { id: "summary-purpose", label: "Purpose and reliance (8 characters)", value: summary.purpose, minimum: 8 },
    { id: "summary-reviewer", label: "Reviewer (3 characters)", value: summary.reviewer, minimum: 3 },
    { id: "summary-evidence", label: "Evidence explanation (20 characters)", value: summary.evidence, minimum: 20 },
    ...summary.issues.map((value, index) => ({ id: `summary-issue-${index}`, label: `Issue ${index + 1} (12 characters)`, value, minimum: 12 })),
    ...summary.actions.flatMap((item, index) => ([
      { id: `summary-action-${index}`, label: `Step ${index + 1} action (8 characters)`, value: item.action, minimum: 8 },
      { id: `summary-reason-${index}`, label: `Step ${index + 1} reason (8 characters)`, value: item.reason, minimum: 8 },
      { id: `summary-owner_timing-${index}`, label: `Step ${index + 1} owner and timing (3 characters)`, value: item.owner_timing, minimum: 3 },
    ])),
    { id: "summary-conversation", label: "Review conversation (8 characters)", value: summary.conversation, minimum: 8 },
  ].filter((field) => field.value.trim().length < field.minimum);
  const summaryComplete = summaryRequirements.length === 0;
  const releaseRequirements = detail ? [
    ...(detail.review.payment_status === "unconfirmed" ? [{ id: "pilot-payment", label: "Record payment evidence or an authorised waiver" }] : []),
    ...(!detail.summary_fingerprint || summaryDirty ? [{ id: "pilot-summary", label: "Save and preview the client summary" }] : []),
    ...Object.entries(detail.checks).filter(([key]) => !checks[key]).map(([key, label]) => ({ id: `pilot-check-${key}`, label })),
    ...(note.trim().length < 30 ? [{ id: "pilot-review-note", label: "Enter an internal conclusion of at least 30 characters" }] : []),
  ] : [];
  const releaseReady = detail && detail.summary_fingerprint && !summaryDirty
    && Object.keys(detail.checks).every((key) => checks[key]) && note.trim().length >= 30 && detail.review.payment_status !== "unconfirmed";

  return <>
    <section className="panel">
      <span className="eyebrow">Private pilot operations</span>
      <h1>Review and release</h1>
      <p>Generation creates an operator draft. Check the source evidence and final PDF, record settled payment or an authorised waiver, then release the exact version for manual delivery.</p>
      <p>{enabled ? "Operator-only intake is enabled. Registration is closed; pilot reports do not trigger customer emails." : "Pilot mode is not enabled in this server. Use the documented private pilot launcher before starting pilot work."}</p>
      <div className="wizard-delivery-actions"><Link className="button button-primary" href="/wizard">Prepare a valuation</Link><Link className="button button-secondary" href="/pilot">Review draft offer</Link><button className="button button-secondary" disabled={queueLoading || busy} onClick={() => { setError(""); void refresh().catch((err) => setError(String(err))); }}>Refresh queue</button></div>
    </section>
    {error && <div className="alert alert-error" role="alert">{error}</div>}
    {message && <div className="alert alert-info" role="status">{message}</div>}
    {needsRefresh && detail && <div className="alert alert-warning">
      <p>Refresh the current report before taking another action.</p>
      <button className="button button-secondary" disabled={busy} onClick={() => void refreshSelected()}>Refresh saved report</button>
    </div>}
    {summaryConflict && detail && <section className="panel" aria-label="Compare saved client summary">
      <h2>Compare the newer saved summary</h2>
      <p>Your draft is still in the editor below. Review the newer saved text before choosing which version to keep.</p>
      {summaryConflict.client_summary && <>
        <p><strong>Purpose</strong> {summaryConflict.client_summary.purpose}</p>
        <p><strong>Reviewer</strong> {summaryConflict.client_summary.reviewer}</p>
        <p><strong>Evidence</strong> {summaryConflict.client_summary.evidence}</p>
        <ul>{summaryConflict.client_summary.issues.map((issue, index) => <li key={index}>{issue}</li>)}</ul>
        <ol>{summaryConflict.client_summary.actions.map((item, index) => <li key={index}>
          {item.action} · {item.reason} · {item.owner_timing}
        </li>)}</ol>
        <p><strong>Review conversation</strong> {summaryConflict.client_summary.conversation}</p>
      </>}
      {[false, true].map((keepDraft) => <button key={String(keepDraft)} className="button button-secondary" onClick={() => {
        const draft = summary;
        adoptDetail(summaryConflict);
        setSummary(keepDraft ? draft : summaryConflict.client_summary ?? emptySummary());
        setChecks({}); setNote(""); setSummaryConflict(null); setNeedsRefresh(false); setError("");
        setMessage(keepDraft ? "Your draft is retained. Review it against the saved version before saving." : "The newer saved summary is loaded.");
      }}>{keepDraft ? "Keep my draft for review" : "Use newer saved summary"}</button>)}
    </section>}
    <section className="panel">
      <h2>Pilot reports</h2>
      <form onSubmit={(event) => {
        event.preventDefault();
        if (queueLoading || busy || !canDiscardEdits()) return;
        setError(""); setDetail(null); setNeedsRefresh(false); setChecks({}); setNote("");
        void refresh(null, filterInput).catch(() => setError("The queue could not be filtered. Please try again."));
      }}>
        <label>Find a business or report number<input type="search" maxLength={120} value={filterInput.search}
          placeholder="Business name or #123" onChange={(event) => setFilterInput({ ...filterInput, search: event.target.value })} /></label>
        <label>Payment record<select value={filterInput.payment} onChange={(event) => setFilterInput({
          ...filterInput, payment: event.target.value as QueueFilters["payment"],
        })}>
          <option value="all">All payment records</option><option value="unconfirmed">Unconfirmed</option>
          <option value="confirmed">Confirmed</option><option value="waived">Waived</option>
        </select></label>
        <button className="button button-secondary" disabled={queueLoading || busy}>Apply queue filters</button>
        <button className="button button-secondary" type="button" disabled={queueLoading || busy} onClick={() => {
          if (!canDiscardEdits()) return;
          setFilterInput(emptyFilters); setError(""); setDetail(null); setNeedsRefresh(false); setChecks({}); setNote("");
          void refresh(null, emptyFilters).catch(() => setError("The queue could not be refreshed. Please try again."));
        }}>Clear queue filters</button>
      </form>
      {queueLoading && !reports.length ? <p role="status">Loading pilot reports…</p> : reports.length === 0 ? <p>{appliedFilters.search || appliedFilters.payment !== "all" ? "No pilot reports match these filters." : "No pilot reports yet."}</p> : <table className="data-table"><thead><tr><th>Business</th><th>Generation</th><th>Payment record</th><th>Release</th><th>Review</th></tr></thead><tbody>{reports.map((report) => <tr key={report.id}>
        <td>{report.name} · #{report.id}</td><td>{report.status} · {report.generation_mode}</td><td>{report.payment_status}</td><td>{report.delivery_status.replaceAll("_", " ")}{report.delivered_at ? " · delivery recorded" : ""}</td><td><button className="button button-secondary" disabled={busy || queueLoading} onClick={() => select(report.id)}>Review #{report.id}</button></td>
      </tr>)}</tbody></table>}
      {nextCursor && <button className="button button-secondary" disabled={queueLoading || busy} onClick={() => {
        setError(""); void refresh(nextCursor).catch((err) => setError(String(err)));
      }}>{queueLoading ? "Loading older reports…" : "Load older reports"}</button>}
    </section>
    {detail && <section className="panel">
      <h2>{detail.report.name} · Report #{detail.report.id}</h2>
      <p>Engine: {detail.report.generation_mode}. Status: {detail.report.status}. Release: {detail.delivery_status.replaceAll("_", " ")}.</p>
      <button className="button button-secondary" disabled={busy} onClick={() => void refreshSelected()}>Refresh report version</button>
      <div className="wizard-delivery-actions"><a className="button button-secondary" href={`/api/backend/admin/pilot/reports/${detail.report.id}/view`} target="_blank" rel="noreferrer">Open operator preview</a><a className="button button-secondary" href={`/api/backend/admin/pilot/reports/${detail.report.id}/pdf`} target="_blank" rel="noreferrer">Review watermarked PDF</a></div>
      <h3 id="pilot-payment">1. Reconcile payment outside AccountIQ</h3>
      <p>Current record: {detail.review.payment_status}{detail.review.payment_reference ? ` · ${detail.review.payment_reference}` : ""}. Check the agreed invoice and bank/provider settlement. A customer screenshot alone is insufficient. The amount is the actual invoice total; this app does not calculate GST.</p>
      <form onSubmit={(event) => { event.preventDefault(); action("payment", { status: paymentStatus, reference, amount_minor: paymentStatus === "waived" ? 0 : Math.round(Number(amount) * 100), note: paymentNote }); }}>
        <label>Payment evidence<select value={paymentStatus} onChange={(event) => setPaymentStatus(event.target.value)}><option value="confirmed">Payment independently confirmed</option><option value="waived">Authorised waiver / fictional sample</option></select></label>
        <label>Invoice / waiver reference<input required minLength={3} maxLength={180} value={reference} onChange={(event) => setReference(event.target.value)} /></label>
        {paymentStatus === "confirmed" && <label>Settled total (NZD)<input required type="number" min="0.01" max="1000000" step="0.01" value={amount} onChange={(event) => setAmount(event.target.value)} /></label>}
        <label>Verification note / reason for waiver<textarea required minLength={20} maxLength={2000} value={paymentNote} onChange={(event) => setPaymentNote(event.target.value)} /></label>
        <button className="button button-secondary" disabled={busy || needsRefresh}>Record payment evidence</button>
      </form>
      <h3>2. Review the complete report</h3>
      <p>A payment record does not approve the report. Any change to the report, research or intake requires a fresh release.</p>
      <fieldset id="pilot-summary">
        <legend>Client-facing findings and exit-readiness summary</legend>
        <p>Write only information intended for the client. Include the report’s dates, currency, range and limitations in the evidence explanation. The reviewer note below remains internal. Keep the summary concise so it fits on one readable page.</p>
        {detail.suggested_evidence && <details className="field-hint">
          <summary>Review a suggested DCF evidence sentence</summary>
          <p>{detail.suggested_evidence}</p>
          <p>Check the range against the report, confirm the currency and date, and add material limitations before saving.</p>
          <button type="button" className="button button-secondary" disabled={busy || needsRefresh || Boolean(summary.evidence.trim())}
            onClick={() => setSummary((current) => current.evidence.trim() ? current : { ...current, evidence: detail.suggested_evidence ?? "" })}>
            Copy suggestion into empty evidence field
          </button>
        </details>}
        <label>Purpose and permitted reliance<input id="summary-purpose" maxLength={180} value={summary.purpose} onChange={(event) => setSummary({ ...summary, purpose: event.target.value })} /></label>
        <label>Reviewer name, role and approved credentials<input id="summary-reviewer" maxLength={120} value={summary.reviewer} onChange={(event) => setSummary({ ...summary, reviewer: event.target.value })} /></label>
        <label>What the evidence supports<textarea id="summary-evidence" maxLength={420} value={summary.evidence} onChange={(event) => setSummary({ ...summary, evidence: event.target.value })} /></label>
        {summary.issues.map((issue, index) => <label key={index}>Issue {index + 1} affecting interpretation
          <textarea id={`summary-issue-${index}`} maxLength={180} value={issue} onChange={(event) => setSummary({ ...summary,
            issues: summary.issues.map((item, i) => i === index ? event.target.value : item) })} />
        </label>)}
        {summary.actions.map((item, index) => <fieldset key={index}>
          <legend>Next step {index + 1}</legend>
          {([["action", "Action or document"], ["reason", "Why it matters"], ["owner_timing", "Owner and agreed timing"]] as const).map(([key, label]) =>
            <label key={key}>{label}<input id={`summary-${key}-${index}`} maxLength={key === "owner_timing" ? 80 : 110} value={item[key]}
              onChange={(event) => setSummary({ ...summary, actions: summary.actions.map((entry, i) =>
                i === index ? { ...entry, [key]: event.target.value } : entry) })} /></label>)}
        </fieldset>)}
        <label>Review conversation<textarea id="summary-conversation" maxLength={160} value={summary.conversation}
          onChange={(event) => setSummary({ ...summary, conversation: event.target.value })} /></label>
        {summaryRequirements.length > 0 && <details className="field-hint">
          <summary>Fields still needed to save the client summary ({summaryRequirements.length})</summary>
          <ul>{summaryRequirements.map((field) => <li key={field.id}><a href={`#${field.id}`}>{field.label}</a></li>)}</ul>
        </details>}
        <button type="button" className="button button-secondary" disabled={busy || needsRefresh || !summaryComplete || !summaryDirty}
          onClick={() => void action("client-summary", {
            fingerprint: detail.report.fingerprint, previous_summary_fingerprint: detail.summary_fingerprint, summary,
          })}>Save client summary draft</button>
        {detail.summary_fingerprint && !summaryDirty && <p><a className="button button-secondary"
          href={`/api/backend/admin/pilot/reports/${detail.report.id}/client-summary-preview`} target="_blank" rel="noreferrer">Preview client summary PDF</a></p>}
        {summaryDirty && <p className="field-hint">Save the summary before reviewing and releasing the report.</p>}
      </fieldset>
      {Object.entries(detail.checks).map(([key, text]) => <label key={key} style={{ display: "block", margin: "12px 0" }}><input id={`pilot-check-${key}`} type="checkbox" checked={checks[key] || false} onChange={(event) => setChecks({ ...checks, [key]: event.target.checked })} /> {text}</label>)}
      <label>Internal reviewer conclusion and limitations<textarea id="pilot-review-note" minLength={30} maxLength={4000} value={note} onChange={(event) => setNote(event.target.value)} /></label>
      {releaseRequirements.length > 0 && <details className="field-hint">
        <summary>Remaining release steps ({releaseRequirements.length})</summary>
        <ul>{releaseRequirements.map((item) => <li key={item.id}><a href={`#${item.id}`}>{item.label}</a></li>)}</ul>
      </details>}
      <div className="wizard-delivery-actions"><button className="button button-primary" disabled={busy || needsRefresh || !releaseReady} onClick={() => action("release", { fingerprint: detail.report.fingerprint, summary_fingerprint: detail.summary_fingerprint, checks, note })}>Release this reviewed version</button></div>
      <label>Reason to hold delivery<textarea minLength={20} maxLength={2000} value={holdNote} onChange={(event) => setHoldNote(event.target.value)} /></label>
      <p>Holding blocks future report downloads. It cannot recall a file already delivered or a download already in progress.</p>
      <button className="button button-secondary" disabled={busy || needsRefresh || holdNote.trim().length < 20} onClick={() => action("hold", { note: holdNote })}>Hold delivery</button>
      {detail.delivery_status === "released" && <>
        <h3>3. Deliver manually and record the outcome</h3>
        <a className="button button-primary" href={`/api/backend/admin/pilot/reports/${detail.report.id}/released-handoff`} download>Download released handoff ZIP</a>
        <a className="button button-secondary" href={`/api/backend/admin/pilot/reports/${detail.report.id}/released-pdf`} download>Download released PDF</a>
        <a className="button button-secondary" href={`/api/backend/admin/pilot/reports/${detail.report.id}/released-client-summary`} download>Download released client summary</a>
        <p>The ZIP contains the report, client summary and a file list with SHA-256 checksums. It is not encrypted. Use the agreed secure channel and verify the recipient. Arrange the review conversation. AccountIQ sends nothing automatically.</p>
        {detail.review.delivered_at ? <p>Manual delivery recorded {detail.review.delivered_at}. See the operator history for details.</p> : <>
          <label>Delivery record (recipient, channel, date and follow-up)<textarea minLength={20} maxLength={2000} value={deliveryNote} onChange={(event) => setDeliveryNote(event.target.value)} /></label>
          <button className="button button-secondary" disabled={busy || needsRefresh || !detail.summary_fingerprint || deliveryNote.trim().length < 20} onClick={() => action("delivered", {
            note: deliveryNote, fingerprint: detail.report.fingerprint, summary_fingerprint: detail.summary_fingerprint,
          })}>Record completed manual delivery</button>
        </>}
      </>}
      <h3>Operator history</h3><ul>{detail.events.map((event, index) => <li key={index}>{event.created_at} · operator {event.operator_id} · {event.action.replaceAll("_", " ")}<details><summary>Record details</summary><pre style={{ whiteSpace: "pre-wrap" }}>{event.detail}</pre></details></li>)}</ul>
    </section>}
  </>;
}
