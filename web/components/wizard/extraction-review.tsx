"use client";

import { useEffect, useState } from "react";
import { ApiError, apiFetch, postJson } from "@/lib/api-client";

type Line = {
  line_index: number;
  statement: string;
  section: string;
  raw_label: string;
  source_page: number;
  values: Record<string, number | null>;
  period_labels?: Record<string, string>;
  canonical_key: string | null;
  mapping_status: string;
  review_note?: string | null;
};
type Review = {
  document_id: number;
  filename: string;
  currency: string | null;
  currency_source: string;
  currency_confirmation_allowed: boolean;
  unit: string | null;
  unit_source: string;
  unit_conflict: boolean;
  unit_confirmation_allowed: boolean;
  review_available: boolean;
  financial_value_warnings?: string[];
  value_review_candidates?: ValueReviewCandidate[];
  line_items: Line[];
  categories: Record<string, Array<{ key: string; label: string }>>;
};

type ValueReviewCandidate = {
  row_id: number;
  statement: string;
  label: string;
  period: string;
  source_page: number;
  unit: string;
  currency: string | null;
  extracted_source_value: number;
  expected_value: number;
  review_original_value: number | null;
  reason: string | null;
  reviewed_at: string | null;
};

type SourceLineConflict = {
  document_id: number;
  statement: string;
  row_key: string;
  source_lines: Array<{ raw_label: string; source_page?: number }>;
};

export function ExtractionReview({ documentIds, sourceLineConflicts = [], onSaved, refreshRequired, onRefreshRequiredChange }: {
  documentIds: number[];
  sourceLineConflicts?: SourceLineConflict[];
  onSaved: () => Promise<void>;
  refreshRequired: boolean;
  onRefreshRequiredChange: (required: boolean) => void;
}) {
  const [reviews, setReviews] = useState<Review[] | null>(null);
  const [choices, setChoices] = useState<Record<number, Record<number, string>>>({});
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [showAll, setShowAll] = useState(false);
  const [busy, setBusy] = useState(true);
  const [message, setMessage] = useState("");
  const [loadError, setLoadError] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const documentIdsKey = documentIds.join(",");
  const sourceLineConflictNeedsReview = sourceLineConflicts.length > 0;

  function amountBasis(review: Review) {
    const unitLabels: Record<string, string> = {
      whole: "whole currency units",
      thousands: "thousands",
      millions: "millions",
    };
    const currency = review.currency?.trim().toUpperCase() || "currency not identified";
    const unit = review.unit?.trim().toLowerCase() || "";
    return `${currency}, ${unitLabels[unit] ?? "unit not identified"}`;
  }

  useEffect(() => {
    let active = true;
    const ids = documentIdsKey.split(",").filter(Boolean).map(Number);
    if (!ids.length) return () => { active = false; };
    void Promise.all(ids.map((id) => apiFetch<Review>(`/wizard/document/${id}/line-items`)))
      .then((loaded) => {
        if (!active) return;
        setReviews(loaded);
        setLoadError(false);
        if (loaded.some((review) => review.currency_confirmation_allowed || review.currency_source === "source_conflict")) {
          setDetailsOpen(true);
        }
        if (loaded.some((review) => review.unit_confirmation_allowed || review.unit_conflict)) {
          setDetailsOpen(true);
        }
        if (loaded.some((review) => review.line_items.some((line) => line.review_note))) {
          setDetailsOpen(true);
        }
        if (loaded.some((review) => review.financial_value_warnings?.length)) {
          setDetailsOpen(true);
        }
        if (loaded.some((review) => review.value_review_candidates?.some((item) => item.review_original_value !== null))) {
          setDetailsOpen(true);
        }
      })
      .catch(() => {
        if (active) {
          setReviews(null);
          setLoadError(true);
          setDetailsOpen(true);
        }
      })
      .finally(() => { if (active) setBusy(false); });
    return () => { active = false; };
  }, [documentIdsKey, loadAttempt]);

  function retryLoading() {
    setLoadError(false);
    setBusy(true);
    setLoadAttempt((attempt) => attempt + 1);
  }

  async function refreshSaved(): Promise<boolean> {
    onRefreshRequiredChange(true);
    setBusy(true);
    setMessage("");
    try {
      const updated = await Promise.all(documentIds.map((id) => apiFetch<Review>(`/wizard/document/${id}/line-items`)));
      await onSaved();
      setReviews(updated);
      onRefreshRequiredChange(false);
      return true;
    } catch {
      setMessage("The source analysis could not be refreshed. Retry the review before continuing.");
      return false;
    } finally { setBusy(false); }
  }

  function writeFailed(error: unknown) {
    // A lost response can follow a successful write. Refresh before allowing
    // further decisions when the server's outcome is unknown.
    if (error instanceof ApiError && error.status === 409) {
      onRefreshRequiredChange(true);
      setMessage("The source changed before this edit could be saved. Refresh the review before continuing.");
      return true;
    }
    const uncertain = !(error instanceof ApiError) || error.status >= 500;
    onRefreshRequiredChange(uncertain);
    if (uncertain) setMessage("We could not confirm whether the change was saved. Retry the review before continuing.");
    return uncertain;
  }

  async function save(documentId: number) {
    setBusy(true);
    onRefreshRequiredChange(true);
    setMessage("");
    try {
      const mappings = Object.entries(choices[documentId] ?? {}).map(([index, key]) => ({ line_index: Number(index), canonical_key: key }));
      await postJson(`/wizard/document/${documentId}/mappings`, { mappings });
      setChoices((current) => ({ ...current, [documentId]: {} }));
      if (await refreshSaved()) setMessage("Classifications saved. AccountIQ will reuse these labels in the same accounting context for your future uploads.");
    } catch (error) {
      // This 409 is a rejected classification requiring more source lines.
      // It is safe to edit and resubmit the complete set without refreshing.
      if (error instanceof ApiError && error.status === 409
        && /show and classify all source lines in this category/i.test(error.message)) {
        onRefreshRequiredChange(false);
        setMessage(error.message);
        setShowAll(true);
        return;
      }
      if (writeFailed(error)) return;
      const detail = error instanceof Error ? error.message : "Could not save classifications.";
      setMessage(detail);
      if (/show and classify all source lines in this category/i.test(detail)) {
        setShowAll(true);
      }
    } finally { setBusy(false); }
  }

  async function confirmCurrency(documentId: number) {
    setBusy(true);
    onRefreshRequiredChange(true);
    setMessage("");
    try {
      await postJson(`/wizard/document/${documentId}/currency-confirmation`, { currency: "NZD" });
      if (await refreshSaved()) setMessage("NZD confirmation saved. The report will disclose that you confirmed the currency because it was not identified in the source.");
    } catch (error) {
      if (writeFailed(error)) return;
      setMessage(error instanceof Error ? error.message : "Could not confirm the statement currency.");
    } finally { setBusy(false); }
  }

  async function confirmUnit(documentId: number, unit: string) {
    setBusy(true);
    onRefreshRequiredChange(true);
    setMessage("");
    try {
      await postJson(`/wizard/document/${documentId}/unit-confirmation`, { unit });
      if (await refreshSaved()) setMessage(`Scale confirmation saved as ${unit === "whole" ? "whole currency units" : unit}. AccountIQ will disclose that you confirmed the scale after checking the original statement.`);
    } catch (error) {
      if (writeFailed(error)) return;
      setMessage(error instanceof Error ? error.message : "Could not confirm the statement scale.");
    } finally { setBusy(false); }
  }

  const currencyNeedsReview = Boolean(reviews?.some(
    (review) => review.currency_confirmation_allowed || review.currency_source === "source_conflict",
  ));
  const unitNeedsReview = Boolean(reviews?.some(
    (review) => review.unit_confirmation_allowed || review.unit_conflict,
  ));

  return (
    <details className="upload-guidance-panel extraction-review" open={detailsOpen || refreshRequired || currencyNeedsReview || unitNeedsReview || sourceLineConflictNeedsReview} onToggle={(event) => {
      setDetailsOpen(event.currentTarget.open);
    }}>
      <summary>Review extracted figures, currency and scale</summary>
      <p>Check unfamiliar labels and the currency and scale against the original pages. Confirmed categories update this statement and help AccountIQ read your next upload. Currency and scale confirmations apply only to this statement and are disclosed in the report.</p>
      <label><input type="checkbox" checked={showAll} onChange={(event) => setShowAll(event.target.checked)} /> Show already classified lines too</label>
      {busy ? <p role="status">Updating financial classifications…</p> : null}
      {loadError && <div className="alert alert-warning" role="alert">
        <p>Source lines could not be loaded. Your uploaded statements are still in your workspace.</p>
        <button type="button" className="button button-secondary" onClick={retryLoading}>Retry source review</button>
      </div>}
      {refreshRequired && <div className="alert alert-warning" role="alert">
        <p>Check the current source changes with a refreshed analysis before continuing.</p>
        <button type="button" className="button button-secondary" disabled={busy} onClick={() => {
          void refreshSaved().then((refreshed) => {
            if (refreshed) setMessage("Source review refreshed. Check the current figures before continuing.");
          });
        }}>Retry saved review</button>
      </div>}
      {message ? <p role="status">{message}</p> : null}
      {reviews?.map((review) => (
        <section key={review.document_id}>
          <h3>{review.filename}</h3>
          <a href={`/api/backend/wizard/document/${review.document_id}/source`} target="_blank" rel="noreferrer">Open original statement</a>
          {review.value_review_candidates?.length ? (
            <SourceAmountReview documentId={review.document_id} candidates={review.value_review_candidates}
              onWriteStart={() => onRefreshRequiredChange(true)}
              onWriteError={writeFailed}
              busy={busy || refreshRequired} onChange={async () => {
                if (await refreshSaved()) setMessage("Source amount review updated. Check the recalculated analysis before continuing. Existing reports are unchanged.");
              }} />
          ) : null}
          {review.financial_value_warnings?.length ? (
            <div className="alert alert-warning" role="alert">
              <strong>Some extracted amounts need checking</strong>
              <p>AccountIQ left these amounts out of the financial analysis. Check each line against the original statement and upload a clear copy before relying on the results.</p>
              <ul>{review.financial_value_warnings.map((warning, index) => <li key={`${warning}-${index}`}>{warning}</li>)}</ul>
            </div>
          ) : null}
          {review.currency_source === "source_conflict" ? (
            <div className="alert alert-error" role="alert">
              <strong>Different currencies appear in the statement headings</strong>
              <p>AccountIQ cannot convert currencies or safely combine these amounts. Upload a complete financial statement pack with one reporting currency.</p>
            </div>
          ) : review.currency_confirmation_allowed ? (
            <div className="alert alert-warning">
              <strong>Reporting currency needs confirmation</strong>
              <p>AccountIQ could not identify this file’s currency. Check the original statement, including each financial statement page. Confirm only if every amount is in New Zealand dollars (NZD); a “$” sign alone does not identify NZD. If it is in another currency, upload a complete NZD translation.</p>
              <button type="button" className="button button-secondary" disabled={busy || refreshRequired} onClick={() => void confirmCurrency(review.document_id)}>I checked this file; confirm it is in NZD</button>
            </div>
          ) : review.currency_source === "user_confirmed" ? (
            <p className="alert alert-info" role="status">You confirmed this file is in NZD after checking the original statement. AccountIQ will disclose that confirmation in the report.</p>
          ) : review.currency && review.currency !== "NZD" ? (
            <div className="alert alert-warning">
              <strong>This file is in {review.currency}</strong>
              <p>AccountIQ does not convert currencies. Upload a complete NZD translation before preparing a valuation or credit paper.</p>
            </div>
          ) : null}
          {review.unit_conflict ? (
            <div className="alert alert-error" role="alert">
              <strong>Different reporting scales appear in this statement pack</strong>
              <p>AccountIQ cannot safely combine these amounts. Upload a complete statement pack reported in one consistent scale.</p>
            </div>
          ) : review.unit_confirmation_allowed ? (
            <ScaleConfirmation review={review} busy={busy || refreshRequired} onConfirm={confirmUnit} />
          ) : review.unit_source === "user_confirmed" ? (
            <p className="alert alert-info" role="status">You confirmed this file’s reporting scale after checking the original statement. AccountIQ will disclose that confirmation in the report.</p>
          ) : null}
          {!review.review_available ? <p>Re-upload this statement to enable source-line review.</p> : (
            <>
              <p className="table-scroll-help">On a phone, swipe this source table sideways to see every period and category.</p>
              <p className="field-hint">Amounts are shown in the currency and unit AccountIQ interpreted for this file: {amountBasis(review)}. Check the linked original page to confirm currency and scale before saving a category.</p>
              <div className="report-table-wrap financial-table-scroll" role="group" aria-label="Extracted source lines by period and category" tabIndex={0}>
                <table>
                  <thead><tr><th>Source line</th><th>Amounts ({amountBasis(review)})</th><th>Category</th></tr></thead>
                  <tbody>{review.line_items.filter((line) => showAll || sourceLineConflictNeedsReview || !line.canonical_key).map((line) => {
                    const conflictingSourceLine = sourceLineConflicts.some((conflict) =>
                      conflict.document_id === review.document_id
                      && conflict.statement === line.statement
                      && conflict.row_key === line.canonical_key
                      && (
                        conflict.source_lines.some((sourceLine) =>
                          sourceLine.source_page !== undefined
                            ? sourceLine.source_page === line.source_page
                            : sourceLine.raw_label === line.raw_label,
                        )
                        || conflict.source_lines.every((sourceLine) => sourceLine.source_page === undefined)
                      ),
                    );
                    return (
                    <tr key={line.line_index} data-line-index={line.line_index} className={conflictingSourceLine ? "financial-source-line-conflict" : undefined}>
                      <td>{line.raw_label}<small> <a href={`/api/backend/wizard/document/${review.document_id}/source#page=${line.source_page}`} target="_blank" rel="noreferrer">Page {line.source_page}</a> · {line.statement.toUpperCase()} · {line.section.replaceAll("_", " ")}</small>{line.review_note ? <small className="financial-source-review-note">{line.review_note}</small> : null}{conflictingSourceLine ? <small className="financial-source-conflict-note">Conflicting extracted value · check this line against the original</small> : null}</td>
                      <td>{Object.entries(line.values).map(([year, value]) => {
                        const periodLabel = year.startsWith("ASAT:")
                          ? line.period_labels?.[year] ?? year
                          : year;
                        return <div key={year}>{periodLabel}: {value === null ? "—" : value.toLocaleString("en-NZ")}</div>;
                      })}</td>
                      <td>
                        <select aria-label={`Category for ${line.raw_label} in ${line.section.replaceAll("_", " ") || line.statement} on page ${line.source_page}`} disabled={busy || refreshRequired}
                          value={choices[review.document_id]?.[line.line_index] ?? line.canonical_key ?? ""}
                          onChange={(event) => {
                            const value = event.target.value;
                            setChoices((current) => {
                              const updated = { ...current[review.document_id] };
                              if (value) updated[line.line_index] = value; else delete updated[line.line_index];
                              return { ...current, [review.document_id]: updated };
                            });
                          }}>
                          <option value="">Choose a category</option>
                          {review.categories[line.statement]?.map((category) => <option key={category.key} value={category.key}>{category.label}</option>)}
                          <option value="ignore">Supporting line / do not count separately</option>
                        </select>
                      </td>
                    </tr>
                  );})}</tbody>
                </table>
              </div>
              <button type="button" className="button button-secondary" disabled={busy || refreshRequired || !Object.keys(choices[review.document_id] ?? {}).length} onClick={() => void save(review.document_id)}>Confirm classifications for this statement</button>
            </>
          )}
        </section>
      ))}
    </details>
  );
}

function SourceAmountReview({ documentId, candidates, busy, onChange, onWriteStart, onWriteError }: {
  documentId: number; candidates: ValueReviewCandidate[]; busy: boolean; onChange: () => Promise<void>;
  onWriteStart: () => void; onWriteError: (error: unknown) => boolean;
}) {
  const [selected, setSelected] = useState("");
  const [amount, setAmount] = useState("");
  const [reason, setReason] = useState("transcription");
  const [confirmed, setConfirmed] = useState(false);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const candidate = candidates.find((item) => String(item.row_id) === selected);
  const reviewed = candidates.filter((item) => item.review_original_value !== null);
  const validAmount = amount.trim() !== "" && Number.isFinite(Number(amount)) && Math.abs(Number(amount)) <= 1e15;

  async function save() {
    if (!candidate || !confirmed || !validAmount || saving) return;
    setSaving(true);
    onWriteStart();
    setError("");
    try {
      await postJson(`/wizard/document/${documentId}/value-review`, {
        row_id: candidate.row_id, expected_value: candidate.expected_value,
        source_value: Number(amount), reason, confirmed_source: confirmed,
      });
      setSelected(""); setAmount(""); setConfirmed(false);
      await onChange();
    } catch (cause) {
      if (onWriteError(cause)) {
        setSelected(""); setAmount(""); setConfirmed(false);
      } else setError(cause instanceof Error ? cause.message : "Could not save the source amount.");
    }
    finally { setSaving(false); }
  }

  async function undo(rowId: number) {
    if (saving) return;
    setSaving(true);
    onWriteStart();
    setError("");
    try {
      await apiFetch(`/wizard/document/${documentId}/value-review/${rowId}`, { method: "DELETE" });
      await onChange();
    } catch (cause) {
      if (!onWriteError(cause)) setError(cause instanceof Error ? cause.message : "Could not restore the extracted amount.");
    }
    finally { setSaving(false); }
  }

  const disabled = busy || saving;

  return <details className="upload-guidance-panel">
    <summary>Correct a misread PDF amount</summary>
    <p>Use this only to transcribe a figure from the original PDF page and period. It cannot change a category, period, scale or aggregate. Corrections are disclosed in new reports and remain subject to review.</p>
    {reviewed.length ? <ul>{reviewed.map((item) => <li key={item.row_id}>
      {item.label} · {item.period} · calculation amount {item.review_original_value?.toLocaleString("en-NZ")} → {item.expected_value.toLocaleString("en-NZ")} {item.currency} {item.unit} · {item.reason?.replaceAll("_", " ")}{" "}
      <a href={`/api/backend/wizard/document/${documentId}/source#page=${item.source_page}`} target="_blank" rel="noreferrer">Page {item.source_page}</a>{" "}
      <button type="button" className="button button-secondary" disabled={disabled} onClick={() => void undo(item.row_id)}>Restore extracted amount</button>
    </li>)}</ul> : null}
    <label>Source amount to review
      <select value={selected} disabled={disabled} onChange={(event) => {
        setSelected(event.target.value); setAmount(""); setConfirmed(false); setError("");
      }}>
        <option value="">Choose a source line and period</option>
        {candidates.filter((item) => item.review_original_value === null).map((item) => (
          <option key={item.row_id} value={item.row_id}>{item.label} · {item.period} · page {item.source_page}</option>
        ))}
      </select>
    </label>
    {candidate ? <>
      <p>Extracted source amount {candidate.extracted_source_value.toLocaleString("en-NZ")} {candidate.currency} {candidate.unit}.{" "}
        <a href={`/api/backend/wizard/document/${documentId}/source#page=${candidate.source_page}`} target="_blank" rel="noreferrer">Open page {candidate.source_page}</a>
      </p>
      <label>Amount as printed on the PDF
        <input type="number" step="any" min={-1e15} max={1e15} value={amount} disabled={disabled} onChange={(event) => {
          setAmount(event.target.value); setConfirmed(false);
        }} />
      </label>
      {amount.trim() && !validAmount ? <p className="field-hint">Enter a finite amount within 1 quadrillion source units.</p> : null}
      <label>Reason for transcription
        <select value={reason} disabled={disabled} onChange={(event) => { setReason(event.target.value); setConfirmed(false); }}>
          <option value="transcription">Text or OCR misread</option>
          <option value="decimal_separator">Decimal separator</option>
          <option value="sign">Sign transcription</option>
        </select>
      </label>
      <label><input type="checkbox" checked={confirmed} disabled={disabled} onChange={(event) => setConfirmed(event.target.checked)} />
        I checked this amount, period and unit against the original PDF page.
      </label>
      <button type="button" className="button button-secondary" disabled={disabled || !confirmed || !validAmount}
        onClick={() => void save()}>Save source transcription</button>
    </> : null}
    {error ? <p className="alert alert-error" role="alert">{error}</p> : null}
  </details>;
}

function ScaleConfirmation({ review, busy, onConfirm }: {
  review: Review;
  busy: boolean;
  onConfirm: (documentId: number, unit: string) => void;
}) {
  const [unit, setUnit] = useState("");
  return (
    <div className="alert alert-warning">
      <strong>Reporting scale needs confirmation</strong>
      <p>AccountIQ could not determine whether these amounts are whole dollars, thousands or millions. Open the original statement and check the heading on each financial statement page. Financial ratios, cash amounts and report calculations stay unavailable until you confirm the scale.</p>
      <label htmlFor={`unit-confirmation-${review.document_id}`}>Scale shown on the statement
        <select id={`unit-confirmation-${review.document_id}`} value={unit} disabled={busy} onChange={(event) => setUnit(event.target.value)}>
          <option value="">Choose the scale</option>
          <option value="whole">Whole currency units</option>
          <option value="thousands">Thousands</option>
          <option value="millions">Millions</option>
        </select>
      </label>
      <button type="button" className="button button-secondary" disabled={busy || !unit || !review.review_available} onClick={() => onConfirm(review.document_id, unit)}>
        I checked this statement; confirm its scale
      </button>
      {!review.review_available ? <p>Re-upload this statement to enable source review and scale confirmation.</p> : null}
    </div>
  );
}
