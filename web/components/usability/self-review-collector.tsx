"use client";

import { useRef, useState } from "react";
import {
  parseSelfReview, parseSelfReviewCollection, selfReviewCodes, selfReviewTaskLabels, summarizeSelfReviews,
  type AssignedSelfReview, type SelfReviewCode,
} from "@/lib/self-guided-review";
import styles from "./facilitator-review.module.css";
import { useReviewExitWarning } from "./use-review-exit-warning";

export function SelfReviewCollector() {
  const [code, setCode] = useState<SelfReviewCode>("O1");
  const [records, setRecords] = useState<AssignedSelfReview[]>([]);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [exportedSnapshot, setExportedSnapshot] = useState("");
  const [error, setError] = useState("");
  const importing = useRef(false);
  const summary = summarizeSelfReviews(records);
  useReviewExitWarning(records.length > 0 && JSON.stringify(records) !== exportedSnapshot);

  async function importReview(file: File | undefined) {
    if (!file || importing.current) return;
    importing.current = true;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      if (file.size > 65536) throw new Error("The review exceeds 64 KB.");
      const review = parseSelfReview(JSON.parse(await file.text()) as unknown);
      if (!selfReviewCodes(review.role).includes(code)) throw new Error("Choose an anonymous code matching the review's role.");
      if (records.some((item) => item.code === code && item.review.mode === review.mode)) {
        throw new Error("This participant and review area are already recorded. Remove the earlier copy first.");
      }
      setRecords((current) => [...current, { code, review }]);
      setMessage("Self-guided review added.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not read the review.");
    } finally {
      importing.current = false;
      setBusy(false);
    }
  }

  async function restoreCollection(file: File | undefined) {
    if (!file || importing.current) return;
    importing.current = true;
    setBusy(true); setError(""); setMessage("");
    try {
      if (records.length) throw new Error("Remove the current collection before restoring a saved one.");
      if (file.size > 65536) throw new Error("The collection exceeds 64 KB.");
      const restored = parseSelfReviewCollection(JSON.parse(await file.text()) as unknown);
      setRecords(restored);
      setExportedSnapshot(JSON.stringify(restored));
      setMessage("Saved collection restored. Its summary was recalculated from the anonymous records.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not restore the collection.");
    } finally {
      importing.current = false; setBusy(false);
    }
  }

  function downloadSummary() {
    const content = { version: 1, type: "self-reported usability summary", records, summary };
    const url = URL.createObjectURL(new Blob([JSON.stringify(content, null, 2)], { type: "application/json" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "accountiq-self-guided-summary.json";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    setExportedSnapshot(JSON.stringify(records));
  }

  return <section className={`panel ${styles.review}`} aria-labelledby="self-collection-title">
    <h2 id="self-collection-title">Collect self-guided reviews</h2>
    <p>Import downloaded self-guided reviews one at a time. Assign the same anonymous participant code across review areas. These responses remain separate from facilitated observations and are cleared when you leave.</p>
    <label>Anonymous participant code
      <select value={code} disabled={busy} onChange={(event) => setCode(event.target.value as SelfReviewCode)}>
        {(["O1", "O2", "A1", "A2", "X1", "X2"] as const).map((item) =>
          <option key={item} value={item}>{item} · {item.startsWith("O") ? "Owner" : item.startsWith("A") ? "Adviser" : "Other"}</option>)}
      </select>
    </label>
    <label>Import self-guided review JSON
      <input type="file" accept=".json,application/json" disabled={busy} onChange={(event) => {
        const file = event.target.files?.[0];
        void importReview(file);
        event.target.value = "";
      }} />
    </label>
    <label>Restore saved collection JSON
      <input type="file" accept=".json,application/json" disabled={busy || records.length > 0} onChange={(event) => {
        const file = event.target.files?.[0];
        void restoreCollection(file);
        event.target.value = "";
      }} />
    </label>
    {error && <p className="alert alert-error" role="alert">{error}</p>}
    {message && <p role="status">{message}</p>}
    {records.length === 0 ? <p>No self-guided reviews imported.</p> : <>
      <ul className={styles.records}>{records.map(({ code: assigned, review }) => <li key={`${assigned}-${review.mode}`}>
        <span>{assigned} · {review.mode} · {review.role}</span>
        <button type="button" className="button button-secondary" disabled={busy} onClick={() => {
          setRecords((current) => current.filter((item) => item.code !== assigned || item.review.mode !== review.mode));
          setMessage("Review removed."); setError("");
        }}>Remove self-guided review</button>
      </li>)}</ul>
      {summary.filter((area) => area.count > 0).map((area) => <div key={area.mode}>
        <h3>{area.mode === "public" ? "Public pages" : "Workspace"} self-reported summary</h3>
        <p>{area.count} reviews · {area.roles.owner} owners · {area.roles.adviser} advisers · {area.roles.other} other. Each task counts only participants asked that task.</p>
        <div className={styles.tableWrap} role="region" tabIndex={0} aria-label={`${area.mode} self-reported tasks`}>
          <table><thead><tr><th>Task</th><th>Participants</th><th>Clear</th><th>Some questions</th><th>Unclear</th><th>Reasons</th></tr></thead>
            <tbody>{area.tasks.filter((task) => task.count > 0).map((task) => <tr key={task.task}>
              <th scope="row">{selfReviewTaskLabels[task.task]}</th><td>{task.byRole.owner} owners, {task.byRole.adviser} advisers, {task.byRole.other} other</td>
              <td>{task.clear}</td><td>{task.somewhat}</td><td>{task.unclear}</td>
              <td>{Object.entries(task.reasons).map(([reason, count]) => `${reason} (${count})`).join(", ") || "None"}</td>
            </tr>)}</tbody></table>
        </div>
      </div>)}
      <button type="button" className="button button-secondary" disabled={busy} onClick={downloadSummary}>Download self-reported summary</button>
      <p className="field-hint">The download includes anonymous records so you can restore this collection later. Self-reports describe perceived clarity. They do not verify task completion or establish independent approval.</p>
    </>}
  </section>;
}
