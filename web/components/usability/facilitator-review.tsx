"use client";

import { useRef, useState } from "react";
import {
  parseReviewRecord, reviewActionPlan, reviewCoverage, reviewProtocolAudit, reviewSummary, reviewTasks, TASK_PROMPTS,
  type Outcome, type ReviewCode, type ReviewMode, type ReviewRecord,
} from "@/lib/usability-review";
import styles from "./facilitator-review.module.css";
import { useReviewExitWarning } from "./use-review-exit-warning";

type ObservationInput = { outcome: string; minutes: string; confidence: string; severity: string; note: string };
type Setup = { code: ReviewCode; mode: ReviewMode; date: string; device: ReviewRecord["device"]; consent: boolean };
const emptyObservation = (): ObservationInput => ({ outcome: "", minutes: "", confidence: "", severity: "", note: "" });
const recordKey = (record: Pick<ReviewRecord, "code" | "mode">) => `${record.code}-${record.mode}`;

function download(name: string, content: string, type: string) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function FacilitatorReview() {
  const [setup, setSetup] = useState<Setup>({ code: "O1", mode: "public", date: "", device: "desktop", consent: false });
  const [active, setActive] = useState<Setup | null>(null);
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [inputs, setInputs] = useState<Record<string, ObservationInput>>({});
  const [records, setRecords] = useState<ReviewRecord[]>([]);
  const [exported, setExported] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [importing, setImporting] = useState(false);
  const importInProgress = useRef(false);
  const actionPlan = reviewActionPlan(records);
  const protocolAudit = reviewProtocolAudit(records);
  const hasDraft = Boolean(active && Object.values(inputs).some((input) => Object.values(input).some(Boolean)));
  const hasUnexportedRecords = records.some((record) => exported[recordKey(record)] !== JSON.stringify(record));
  useReviewExitWarning(hasDraft || hasUnexportedRecords);

  function start() {
    if (importInProgress.current) return;
    setError("");
    setMessage("");
    if (!setup.consent || !setup.date) { setError("Confirm consent and enter the session date first."); return; }
    if (records.some((record) => recordKey(record) === recordKey(setup))) {
      setError("This session is already in the review. Remove it before recording it again."); return;
    }
    setActive({ ...setup });
    setInputs({});
  }

  function update(task: string, field: keyof ObservationInput, value: string) {
    setInputs((current) => ({ ...current, [task]: { ...(current[task] ?? emptyObservation()), [field]: value } }));
  }

  function editSession(record: ReviewRecord) {
    if (importInProgress.current) return;
    setEditingKey(recordKey(record));
    setActive({ code: record.code, mode: record.mode, date: record.date, device: record.device, consent: true });
    setInputs(Object.fromEntries(record.observations.map((item) => [item.task, {
      outcome: item.outcome, minutes: String(item.minutes), confidence: String(item.confidence),
      severity: String(item.severity), note: item.note,
    }])));
    setError("");
    setMessage("");
  }

  function addSession() {
    if (!active) return;
    setError("");
    try {
      const record = parseReviewRecord({
        version: 1, code: active.code, mode: active.mode, date: active.date, device: active.device, consent: true,
        observations: reviewTasks(active.mode, active.code).map(([task]) => {
          const input = inputs[task] ?? emptyObservation();
          if (!input.outcome || !input.minutes || !input.confidence || !input.severity) {
            throw new Error("Complete the outcome, time, confidence and severity for every task.");
          }
          return { task, outcome: input.outcome as Outcome, minutes: Number(input.minutes),
            confidence: Number(input.confidence), severity: Number(input.severity), note: input.note };
        }),
      });
      setRecords((current) => editingKey
        ? current.map((item) => recordKey(item) === editingKey ? record : item)
        : [...current, record]);
      setActive(null);
      setEditingKey(null);
      setInputs({});
      setSetup((current) => ({ ...current, consent: false }));
      setMessage(editingKey ? "Session updated. Download the revised record before leaving the page."
        : "Session added to this review. Download a copy before leaving the page.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not add this session.");
    }
  }

  async function importFiles(files: FileList | null) {
    if (!files?.length || importInProgress.current) return;
    importInProgress.current = true;
    setImporting(true);
    setError("");
    setMessage("");
    try {
      if (files.length > 8) throw new Error("Choose up to eight session files.");
      const incoming: ReviewRecord[] = [];
      for (const file of Array.from(files)) {
        if (file.size > 65536) throw new Error("A session file exceeds 64 KB.");
        incoming.push(parseReviewRecord(JSON.parse(await file.text()) as unknown));
      }
      const keys = [...records, ...incoming].map(recordKey);
      if (new Set(keys).size !== keys.length) throw new Error("A session code and protocol already exists. Remove the existing record first.");
      setRecords((current) => [...current, ...incoming]);
      setExported((current) => ({
        ...current, ...Object.fromEntries(incoming.map((record) => [recordKey(record), JSON.stringify(record)])),
      }));
      setMessage(`Imported ${incoming.length} anonymous session record(s) into this review.`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not import session files.");
    } finally {
      importInProgress.current = false;
      setImporting(false);
    }
  }

  return <div className={styles.review}>
    <div className={styles.notice}>
      <strong>Local facilitator tool</strong>
      <p>Records stay in this page until you download them. Reloading or leaving clears the review. Do not enter names, contact details, client information, credentials or financial figures. Use only fictional examples.</p>
    </div>
    {!active ? <section className="panel" aria-labelledby="session-setup">
      <h2 id="session-setup">Record a session</h2>
      <div className={styles.grid}>
        <label>Anonymous session code
          <select value={setup.code} onChange={(event) => setSetup({ ...setup, code: event.target.value as ReviewCode })}>
            {["O1", "O2", "A1", "A2"].map((code) => <option key={code} value={code}>{code} · {code.startsWith("O") ? "Owner" : "Adviser"}</option>)}
          </select>
        </label>
        <label>Protocol
          <select value={setup.mode} onChange={(event) => setSetup({ ...setup, mode: event.target.value as ReviewMode })}>
            <option value="public">Public pages</option><option value="workspace">Workspace</option>
          </select>
        </label>
        <label>Session date
          <input type="date" value={setup.date} onChange={(event) => setSetup({ ...setup, date: event.target.value })} />
        </label>
        <label>Device
          <select value={setup.device} onChange={(event) => setSetup({ ...setup, device: event.target.value as ReviewRecord["device"] })}>
            <option value="desktop">Desktop</option><option value="mobile">Mobile</option>
          </select>
        </label>
      </div>
      <label className={styles.consent}><input type="checkbox" checked={setup.consent} onChange={(event) => setSetup({ ...setup, consent: event.target.checked })} />
        The participant agreed to anonymous notes and can stop at any time.
      </label>
      <p>If they decline, do not record a session. Ask the neutral prompts in the facilitator protocol before scoring.</p>
      <button className="button button-primary" type="button" disabled={importing} onClick={start}>Start observation sheet</button>
    </section> : <section className="panel" aria-labelledby="observation-title">
      <h2 id="observation-title">Observation sheet · {active.code} · {active.mode === "public" ? "Public pages" : "Workspace"}</h2>
      <p>Record the first attempt before explaining the answer. Severity 3 means unsafe disclosure or material reliance on an unapproved result.</p>
      {reviewTasks(active.mode, active.code).map(([task, label], index) => {
        const input = inputs[task] ?? emptyObservation();
        return <fieldset className={styles.task} key={task}>
          <legend>{index + 1}. {label}</legend>
          <p className={styles.prompt}>Ask without directing the participant. “{TASK_PROMPTS[task]}”</p>
          <div className={styles.grid}>
            <label>Outcome
              <select value={input.outcome} onChange={(event) => update(task, "outcome", event.target.value)}>
                <option value="">Choose outcome</option><option value="unaided">Unaided</option><option value="assisted">Assisted</option><option value="not completed">Not completed</option>
              </select>
            </label>
            <label>Time in minutes
              <input type="number" min="0" max="180" step="0.1" value={input.minutes} onChange={(event) => update(task, "minutes", event.target.value)} />
            </label>
            <label>Confidence
              <select value={input.confidence} onChange={(event) => update(task, "confidence", event.target.value)}>
                <option value="">Choose 1–5</option>{[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
              </select>
            </label>
            <label>Issue severity
              <select value={input.severity} onChange={(event) => update(task, "severity", event.target.value)}>
                <option value="">Choose severity</option><option value="0">0 · None</option><option value="1">1 · Minor</option><option value="2">2 · Material</option><option value="3">3 · Critical</option>
              </select>
            </label>
          </div>
          <label>Anonymous observation (optional)
            <textarea maxLength={500} value={input.note} onChange={(event) => update(task, "note", event.target.value)} placeholder="Describe the action or confusion without identifying details." />
          </label>
        </fieldset>;
      })}
      <div className={styles.actions}>
        <button className="button button-primary" type="button" onClick={addSession}>{editingKey ? "Save changes" : "Add session to review"}</button>
        <button className="button button-secondary" type="button" onClick={() => {
          setActive(null); setInputs({}); setError("");
          setMessage(editingKey ? "Changes discarded. The previous record is unchanged." : "Observation sheet discarded.");
          setEditingKey(null);
          setSetup((current) => ({ ...current, consent: false }));
        }}>{editingKey ? "Cancel changes" : "Discard sheet"}</button>
      </div>
    </section>}
    {error ? <p className="alert alert-error" role="alert">{error}</p> : null}
    {message ? <p role="status">{message}</p> : null}
    <section className="panel" aria-labelledby="review-summary">
      <h2 id="review-summary">Review collected sessions</h2>
      <p>Import downloaded session files to compare observations. A critical issue needs a fresh retest. Two material issues on the same task warrant revision and retesting.</p>
      <label>Import anonymous session JSON files
        <input type="file" accept=".json,application/json" multiple disabled={Boolean(active) || importing} onChange={(event) => {
          const files = event.target.files;
          void importFiles(files);
          event.target.value = "";
        }} />
      </label>
      {importing ? <p role="status">Reading session files…</p> : null}
      <section aria-labelledby="protocol-coverage">
        <h3 id="protocol-coverage">Protocol coverage and follow-up</h3>
        <p>Check the planned two owner and two adviser sessions for each protocol. Recorded coverage does not verify participant independence or approve release.</p>
        {protocolAudit.map((audit) => <details key={audit.mode}>
          <summary>{audit.mode === "public" ? "Public pages" : "Workspace"} · {audit.status === "review_needed" ? "Review needed" : "Coverage recorded"}</summary>
          {audit.duplicateCodes.length > 0 && <p>Resolve duplicate codes: {audit.duplicateCodes.join(", ")}.</p>}
          {audit.deviceGaps.map((gap) => <p key={gap}>{gap}</p>)}
          <div className={styles.tableWrap} role="region" tabIndex={0} aria-label={`${audit.mode} protocol coverage`}>
            <table><thead><tr><th>Task</th><th>Missing sessions</th><th>Follow-up</th></tr></thead>
              <tbody>{audit.tasks.map((task) => <tr key={task.task}>
                <th scope="row">{task.label}</th>
                <td>{task.missingCodes.join(", ") || "None"}</td>
                <td>{task.action}
                  {task.criticalCodes.length > 0 && <p>Critical · {task.criticalCodes.join(", ")}</p>}
                  {task.materialCodes.length > 0 && <p>Material · {task.materialCodes.join(", ")}</p>}
                  {task.incompleteCodes.length > 0 && <p>Incomplete · {task.incompleteCodes.join(", ")}</p>}
                  {task.assistedOrLowConfidenceCodes.length > 0 && <p>Assisted or low confidence · {task.assistedOrLowConfidenceCodes.join(", ")}</p>}
                </td>
              </tr>)}</tbody></table>
          </div>
        </details>)}
        <p className="field-hint">A critical issue needs a fresh retest after correction. Keep retest evidence and the independent release decision separately.</p>
      </section>
      {records.length === 0 ? <p>No sessions added.</p> : <>
        <button className="button button-secondary" type="button" disabled={Boolean(active) || importing} onClick={() => {
          const summary = {
            version: 1, recordCount: records.length,
            coverage: { public: reviewCoverage(records, "public"), workspace: reviewCoverage(records, "workspace") },
            public: reviewSummary(records, "public"), workspace: reviewSummary(records, "workspace"),
            actionPlan,
            protocolAudit,
          };
          download("accountiq-usability-summary.json", JSON.stringify(summary, null, 2), "application/json");
        }}>Download summary without notes</button>
        <ul className={styles.records}>{records.map((record) => <li key={recordKey(record)}>
          <span>{record.code} · {record.mode} · {record.date} · {record.device}</span>
          <button className="button button-secondary" type="button" disabled={Boolean(active)} onClick={() => {
            download(`accountiq-${recordKey(record)}.json`, JSON.stringify(record, null, 2), "application/json");
            setExported((current) => ({ ...current, [recordKey(record)]: JSON.stringify(record) }));
          }}>Download record</button>
          <button className="button button-secondary" type="button" disabled={Boolean(active) || importing} onClick={() => editSession(record)}>Edit record</button>
          <button className="button button-secondary" type="button" disabled={Boolean(active) || importing} onClick={() => setRecords((current) => current.filter((item) => recordKey(item) !== recordKey(record)))}>Remove from review</button>
        </li>)}</ul>
        <section aria-labelledby="review-action-plan">
          <h3 id="review-action-plan">Follow-up actions</h3>
          <p>Prioritised from recorded task outcomes, confidence and severity. Review the individual observations before deciding what to change.</p>
          {actionPlan.length ? <ol>{actionPlan.map((item) => <li key={`${item.mode}-${item.task}`}>
            <strong>{item.priority} · {item.label}</strong>
            <p>{item.mode === "public" ? "Public pages" : "Workspace"} · Sessions {item.sessionCodes.join(", ")}</p>
            <p>{item.nextAction}</p>
          </li>)}</ol> : <p>No follow-up flags in the recorded tasks. Coverage and independent review still need checking.</p>}
        </section>
        {(["public", "workspace"] as const).map((mode) => {
          const rows = reviewSummary(records, mode);
          const coverage = reviewCoverage(records, mode);
          return rows.length ? <div key={mode}>
            <h3>{mode === "public" ? "Public pages" : "Workspace"} summary</h3>
            <p>{coverage.owners} of 2 owners and {coverage.advisers} of 2 advisers recorded. {coverage.desktop} desktop and {coverage.mobile} mobile sessions.</p>
            <div className={styles.tableWrap} tabIndex={0} role="region" aria-label={`${mode} task summary`}>
              <table><thead><tr><th>Task</th><th>Unaided</th><th>Assisted</th><th>Incomplete</th><th>Avg. confidence</th><th>Avg. minutes</th><th>Material</th><th>Critical</th><th>Action</th></tr></thead>
                <tbody>{rows.map((row) => <tr key={row.task}><th scope="row">{row.label}</th><td>{row.unaided}</td><td>{row.assisted}</td><td>{row.incomplete}</td><td>{row.averageConfidence.toFixed(1)}</td><td>{row.averageMinutes.toFixed(1)}</td><td>{row.material}</td><td>{row.critical}</td><td>{row.action}</td></tr>)}</tbody>
              </table>
            </div>
          </div> : null;
        })}
        <p>These counts describe recorded observations only. They do not establish market demand or professional approval.</p>
      </>}
    </section>
  </div>;
}
