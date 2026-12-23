"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { postJson } from "@/lib/api-client";

type Debt = { name: string; treatment: "retain" | "refinance"; balance: string | number; interest: string | number; principal: string | number };
type Funding = Record<string, string | number>;
type Answer = { state: "answered" | "unknown"; value?: string | number | Debt[] | Funding };
export type Interview = { version: 1; answers: Record<string, Answer> };
type Question = { key: string; group: string; label: string; help: string; report_use: string; kind: "text" | "choice" | "money" | "date" | "debts" | "funding"; fields?: { key: string; label: string; seed?: number }[]; choices: { value: string; label: string }[]; seed?: string; minimum: number; state: string; value?: unknown };
type InformationGap = { key: string; label: string; action: string; impact: string; question_key?: string };
export type InformationReview = { status: "needs_information" | "ready_for_review"; gaps: InformationGap[]; blocking_gaps?: InformationGap[]; answered_count: number; responded_count: number; unknown_count: number; total_count: number; review_note: string };
type Review = InformationReview & { questions: Question[]; groups: { key: string; label: string }[]; unanswered: string[]; company_name: string; public_context?: { text: string; source_url: string }[]; facts: { label: string; value: number; period: string; source: string }[] };

function hasCompleteAnswer(question: Question, answer: Answer | undefined): boolean {
  if (!answer) return false;
  if (answer.state === "unknown") return true;
  const hasValue = (value: unknown) => value !== undefined && value !== null && value !== "";
  if (question.kind === "funding") {
    if (!answer.value || typeof answer.value !== "object" || Array.isArray(answer.value)) return false;
    const funding = answer.value as Funding;
    return Boolean(question.fields?.every((field) => hasValue(funding[field.key])));
  }
  if (question.kind === "debts") {
    if (!Array.isArray(answer.value) || answer.value.length === 0) return false;
    return (answer.value as Debt[]).every((debt) => Boolean(
      debt.name.trim() && debt.treatment && hasValue(debt.balance)
      && hasValue(debt.interest) && hasValue(debt.principal),
    ));
  }
  return hasValue(answer.value) && !(typeof answer.value === "string" && !answer.value.trim());
}

type Props = {
  companyId: number; reportType: string; sourceDocumentIds: number[]; overrides: Record<string, number>;
  confirmedAnnualPnlPeriods: Array<{ period: string; label: string }>;
  baseAnswers: Record<string, unknown>; initial?: Interview; initialGroup?: number; previous?: Interview;
  onChange: (interview: Interview, group: number) => void; onBack: () => void;
  onSubmit: (answers: Record<string, unknown>) => void; loading: boolean;
};

export function AdaptiveInterview({ companyId, reportType, sourceDocumentIds, overrides, confirmedAnnualPnlPeriods, baseAnswers, initial, initialGroup = 0, previous, onChange, onBack, onSubmit, loading }: Props) {
  const [interview, setInterview] = useState<Interview>(initial ?? { version: 1, answers: {} });
  const [groupIndex, setGroupIndex] = useState(initialGroup);
  const [reviewEdit, setReviewEdit] = useState(false);
  const [review, setReview] = useState<Review | null>(null);
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);
  const requestId = useRef(0);
  const pendingFocus = useRef<string | null>(null);
  const current = useRef(interview);
  const load = useCallback(async (value: Interview, includePublicContext = false) => {
    const id = ++requestId.current;
    setChecking(true); setError("");
    try {
      const result = await postJson<Review>("/wizard/intake-review", {
        company_id: companyId, report_type: reportType, source_document_ids: sourceDocumentIds,
        financial_reconciliation_overrides: overrides,
        confirmed_annual_pnl_periods: confirmedAnnualPnlPeriods,
        intake_answers: { ...baseAnswers, interview: value },
        include_public_context: includePublicContext,
      });
      if (id !== requestId.current) return null;
      setReview((old) => ({ ...result, public_context: result.public_context ?? old?.public_context }));
      return result;
    } catch (err) {
      if (id === requestId.current) setError(err instanceof Error ? err.message : "Could not review your answers. Please try again.");
      return null;
    } finally { if (id === requestId.current) setChecking(false); }
  }, [companyId, reportType, sourceDocumentIds, overrides, confirmedAnnualPnlPeriods, baseAnswers]);

  useEffect(() => { void load(current.current, true); }, [load]);
  useEffect(() => {
    if (!pendingFocus.current || !review) return;
    const key = pendingFocus.current;
    const field = document.getElementById(`interview-${key}`)
      ?? document.getElementById(`interview-${key}-unknown`)
      ?? document.getElementById(`interview-group-${key}`);
    if (field) {
      pendingFocus.current = null;
      field.focus({ preventScroll: true });
      field.scrollIntoView({ block: "center" });
    }
  }, [groupIndex, review]);

  function answer(key: string, value: Answer, refresh = false) {
    const next = { ...interview, answers: { ...interview.answers, [key]: value } };
    current.current = next; setInterview(next); setError(""); onChange(next, groupIndex);
    if (refresh) void load(next);
  }
  function move(index: number) {
    setReviewEdit(false); setError(""); setGroupIndex(index);
    onChange(interview, index); window.scrollTo({ top: 0, behavior: "instant" });
  }
  function gapQuestion(gap: InformationReview["gaps"][number]) {
    const special: Record<string, string> = {
      cash_budget: "cash_budget_basis", partial_interest: "valuation_interest",
      funding_difference: "funding_breakdown", payout_difference: "debt_schedule",
    };
    const key = gap.question_key ?? special[gap.key] ?? gap.key;
    return review?.questions.find((question) => question.key === key);
  }
  function openGap(gap: InformationReview["gaps"][number]) {
    const question = gapQuestion(gap);
    if (!review || !question) return;
    const index = review.groups.findIndex((item) => item.key === question.group);
    if (index < 0) return;
    pendingFocus.current = question.key;
    move(index);
    setReviewEdit(true);
  }
  async function returnToReview() {
    const next = await load(interview);
    if (!next) return;
    const group = next.groups[groupIndex]?.key;
    const unanswered = next.questions.find((q) => q.group === group && q.state === "unanswered");
    if (unanswered) { setError(`Answer “${unanswered.label}” or choose “I don’t know yet”.`); return; }
    move(next.groups.length);
  }
  async function advance() {
    const next = await load(interview);
    if (!next) return;
    const group = next.groups[groupIndex]?.key;
    const unanswered = next.questions.filter((q) => q.group === group && q.state === "unanswered");
    if (unanswered.length) { setError(`Please answer “${unanswered[0].label}” or choose “I don’t know yet”.`); return; }
    move(groupIndex + 1);
  }
  async function submit() {
    const next = await load(interview);
    if (!next) return;
    if (next.unanswered.length) {
      const q = next.questions.find((item) => item.key === next.unanswered[0]);
      move(Math.max(0, next.groups.findIndex((g) => g.key === q?.group)));
      setError("Some follow-up answers are still needed. Answer them or mark them unknown."); return;
    }
    const blockingGaps = next.blocking_gaps ?? [];
    if (blockingGaps.length) {
      const question = next.questions.find((item) => item.key === blockingGaps[0].question_key)
        ?? next.questions.find((item) => item.key === "maintenance_capex");
      pendingFocus.current = question?.key ?? null;
      move(Math.max(0, next.groups.findIndex((g) => g.key === question?.group)));
      setError(blockingGaps[0].action);
      return;
    }
    onSubmit({ ...baseAnswers, interview });
  }
  async function markUnansweredUnknown() {
    if (!review || !group) return;
    const answers = { ...interview.answers };
    for (const question of review.questions.filter((item) => item.group === group.key)) {
      if (!hasCompleteAnswer(question, answers[question.key])) answers[question.key] = { state: "unknown" };
    }
    const next = { ...interview, answers };
    current.current = next; setInterview(next); onChange(next, groupIndex);
    if (!await load(next)) return;
    if (reviewEdit) {
      setReviewEdit(false); setGroupIndex(review?.groups.length ?? groupIndex);
      onChange(next, review?.groups.length ?? groupIndex);
      window.scrollTo({ top: 0, behavior: "instant" }); return;
    }
    const nextIndex = groupIndex + 1;
    setGroupIndex(nextIndex); onChange(next, nextIndex); window.scrollTo({ top: 0, behavior: "instant" });
  }
  const busy = loading || checking;
  const group = review?.groups[groupIndex];
  return <section className="wizard-card adaptive-interview" aria-busy={busy}>
    <span className="eyebrow">{reportType === "valuation_advisory" ? "Valuation" : "Credit paper"} · Additional evidence</span>
    <h1>{group?.label ?? (review ? "Review what the report can support" : "Preparing your follow-up questions")}</h1>
    <p>This tailored follow-up checks facts the accounts and website cannot establish. Extra questions appear only when an answer needs more detail. Use your own words, confirm an earlier answer where shown, or mark an item unknown; the report will show any remaining gaps.</p>
    {error ? <div role="alert" className="alert alert-error">{error}</div> : null}
    {!review ? <button type="button" className="button button-secondary" disabled={busy} onClick={() => void load(interview)}>Reload questions</button> : <>
      <nav className="interview-progress" aria-label="Additional evidence steps">
        {[...review.groups, { key: "review", label: "Review" }].map((g, i) => <button type="button" key={g.key} aria-current={groupIndex === i ? "step" : undefined} onClick={() => reviewEdit && g.key === "review" ? void returnToReview() : move(i)}>{i + 1}. {g.label}</button>)}
      </nav>
      <p role="status">{review.responded_count} of {review.total_count} relevant questions have a response; {review.unknown_count} marked unknown. Follow-ups depend on your answers.</p>
      {groupIndex === 0 && review.facts.length ? <details><summary>Figures already read from your accounts</summary><ul>{review.facts.map((fact) => <li key={fact.label}>{fact.label}: {new Intl.NumberFormat("en-NZ", { maximumFractionDigits: 0 }).format(fact.value)} ({fact.period}) — {fact.source}</li>)}</ul></details> : null}
      {groupIndex === 0 && review.public_context?.length ? <details open><summary>What the approved website says</summary><ul>{review.public_context.map((fact, index) => <li key={index}>{fact.text} <a href={fact.source_url} target="_blank" rel="noreferrer">Source</a></li>)}</ul><p>Confirm or correct this description below. Website claims do not establish financial performance or private contracts.</p></details> : null}
      {group ? review.questions.filter((q) => q.group === group.key).map((q) => {
        const entry = interview.answers[q.key];
        const unknown = entry?.state === "unknown";
        const value = entry?.value ?? "";
        const saved = previous?.answers[q.key];
        const seed = q.seed || (saved?.state === "answered" ? saved.value : undefined) || (q.key === "business_activity" ? review.public_context?.map((fact) => fact.text).join(" ").slice(0, 1900) : undefined);
        const fieldId = `interview-${q.key}`;
        const update = (v: string | number | Debt[] | Funding, refresh = false) => answer(q.key, { state: "answered", value: v }, refresh);
        return <fieldset key={q.key} id={`interview-group-${q.key}`} tabIndex={-1} className="interview-question">
          <legend>{q.label}</legend><p id={`${fieldId}-help`} className="field-help">{q.help}</p>
          {review.blocking_gaps?.some((gap) => gap.question_key === q.key) &&
            <p className="alert alert-warning">Required for this valuation. {unknown ? "Uncheck “I don’t know yet” to enter a supported answer." : "Provide this answer and its supporting reference before preparing the report."}</p>}
          {seed && !entry && typeof seed === "string" ? <div className="interview-previous"><p>{seed}</p><button type="button" className="button button-secondary" onClick={() => update(seed, q.kind === "choice")}>Confirm earlier answer</button></div> : null}
          {!unknown && (q.kind === "funding" ? <div className="interview-debts">
            <p>Main facility requested: {new Intl.NumberFormat("en-NZ", { style: "currency", currency: "NZD", maximumFractionDigits: 0 }).format(Number(baseAnswers.amount_requested ?? 0))}</p>
            {q.fields?.map((field) => {
              const funding = typeof value === "object" && !Array.isArray(value) ? value : {};
              return <label key={field.key}>{field.label}<input type="number" min="0" step="any" value={funding[field.key] ?? ""} onChange={(e) => update({ ...funding, [field.key]: e.target.value })} />
                {field.seed !== undefined && field.seed !== null && funding[field.key] === undefined ? <button type="button" className="button button-secondary" onClick={() => update({ ...funding, [field.key]: field.seed! })}>Use earlier amount: {field.seed}</button> : null}
              </label>;
            })}
          </div> : q.kind === "debts" ? <div className="interview-debts">
            {(Array.isArray(value) ? value : []).map((debt, index, all) => {
              const edit = (key: keyof Debt, v: string) => update(all.map((d, i) => i === index ? { ...d, [key]: v, ...(key === "treatment" && v === "refinance" ? { interest: 0, principal: 0 } : {}) } : d));
              return <fieldset key={index}><legend>Existing debt {index + 1}</legend>
                <label>Lender / facility<input value={debt.name} maxLength={160} onChange={(e) => edit("name", e.target.value)} /></label>
                <label>What happens to this debt?<select value={debt.treatment} onChange={(e) => edit("treatment", e.target.value)}><option value="retain">Retain after settlement</option><option value="refinance">Refinance at settlement</option></select></label>
                <label>Current balance / payout ($)<input type="number" min="0" value={debt.balance} onChange={(e) => edit("balance", e.target.value)} /></label>
                {debt.treatment === "retain" ? <>
                  <label>Interest / fees over next 12 months ($)<input type="number" min="0" value={debt.interest} onChange={(e) => edit("interest", e.target.value)} /></label>
                  <label>Principal over next 12 months ($)<input type="number" min="0" value={debt.principal} onChange={(e) => edit("principal", e.target.value)} /></label>
                </> : <p>Payout funding must be included in the funding plan. This debt has no retained repayments after settlement.</p>}
                <button type="button" className="button button-secondary" onClick={() => update(all.filter((_, i) => i !== index))}>Remove debt {index + 1}</button>
              </fieldset>;
            })}
            <button type="button" className="button button-secondary" onClick={() => update([...(Array.isArray(value) ? value : []), { name: "", treatment: "retain", balance: "", interest: "", principal: "" }])}>Add existing debt</button>
          </div> : q.kind === "choice" ? <select id={fieldId} aria-label={q.label} aria-describedby={`${fieldId}-help`} value={String(value)} onChange={(e) => update(e.target.value, true)}><option value="">Select…</option>{q.choices.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select> : q.kind === "text" ? <textarea id={fieldId} aria-label={q.label} aria-describedby={`${fieldId}-help`} rows={3} maxLength={2000} value={String(value)} onChange={(e) => update(e.target.value)} /> : <input id={fieldId} aria-label={q.label} aria-describedby={`${fieldId}-help`} type={q.kind === "date" ? "date" : "number"} min={q.kind === "money" ? q.minimum : undefined} step={q.kind === "money" ? "any" : undefined} value={String(value)} onChange={(e) => update(e.target.value)} />)}
          <label className="interview-unknown"><input id={`${fieldId}-unknown`} type="checkbox" checked={unknown} onChange={(e) => answer(q.key, e.target.checked ? { state: "unknown" } : { state: "answered", value: "" }, q.kind === "choice")} />I don’t know yet</label>
          <details><summary>How this helps the report</summary><p>{q.report_use}</p></details>
        </fieldset>;
      }) : <div className="interview-review">
        <h2>{review.gaps.length ? `${review.gaps.length} information gaps remain` : "Management answers captured"}</h2>
        <p>{review.review_note}</p>
        {review.gaps.length ? <><p>{review.blocking_gaps?.length ? "Resolve the required model input below before preparing a report. Other gaps can remain visible in a preliminary draft." : "You can return to the questions or prepare a preliminary draft with these gaps explicitly recorded."}</p><ul>{review.gaps.map((gap) => <li key={gap.key}><strong>{gap.label}</strong><p>{gap.impact}</p><span>{gap.action}</span>
          {gapQuestion(gap) ? <div><button type="button" className="button button-secondary" aria-label={`Review answer: ${gap.label}`} onClick={() => openGap(gap)}>Review answer</button></div>
            : gap.key.startsWith("initial_") ? <div><button type="button" className="button button-secondary" aria-label={`Review initial answer: ${gap.label}`} onClick={onBack}>Review initial answers</button></div> : null}
        </li>)}</ul></> : <p>The draft can proceed to adviser review. Answering every question does not verify documents, market assumptions or lender acceptance.</p>}
      </div>}
      {group && review.questions.some((question) => question.group === group.key && !hasCompleteAnswer(question, interview.answers[question.key])) ? <div className="interview-skip-guidance">
        <p>Unknown items remain report gaps. Completed answers are kept; incomplete funding or debt lists in this section will be recorded as unknown.</p>
        <button type="button" className="button button-secondary" disabled={busy} onClick={() => void markUnansweredUnknown()}>Mark unanswered as unknown and continue</button>
      </div> : null}
      <div className="wizard-actions">
        <button type="button" className="button button-secondary" disabled={busy} onClick={() => groupIndex > 0 ? move(groupIndex - 1) : onBack()}>Back</button>
        <button type="button" className="button button-primary" disabled={busy} onClick={() => void (reviewEdit ? returnToReview() : group ? advance() : submit())}>{busy ? "Checking…" : reviewEdit ? "Return to review" : group ? "Continue" : review.blocking_gaps?.length ? "Complete required model inputs" : review.gaps.length ? "Prepare preliminary draft with gaps" : "Prepare report for review"}</button>
      </div>
    </>}
  </section>;
}
