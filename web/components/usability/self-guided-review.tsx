"use client";

import { useState } from "react";
import styles from "./facilitator-review.module.css";
import { useReviewExitWarning } from "./use-review-exit-warning";

const publicTasks = [
  { id: "service", prompt: "Can you explain who AccountIQ is for and how the pilot works?", link: "/", label: "Open homepage" },
  { id: "valuation", prompt: "Can you find the valuation sample and explain what its range means?", link: "/sample-guide#valuation-guide", label: "Open valuation sample guide" },
  { id: "credit", prompt: "Can you explain what the credit sample can tell a lender?", link: "/sample-guide#credit-guide", label: "Open credit sample guide" },
  { id: "next", prompt: "Can you identify the next step and what information you should avoid sharing?", link: "/pilot", label: "Open pilot proposal" },
] as const;

const workspaceTasks = [
  { id: "workspace", prompt: "Can you create a test account and identify the active fictional business?", link: "/login", label: "Open test sign-in" },
  { id: "source", prompt: "Can you review the fictional statement and check its source period and units?", link: "/api/test-fixtures/statement-pack", label: "Open fictional statement" },
  { id: "analysis", prompt: "Can you find cash, debt and working capital in the financial review?", link: "/workspace", label: "Open your workspace" },
  { id: "scenario", prompt: "Can you change a forecast assumption and interpret the cash-flow and balance-sheet results?", link: "/workspace", label: "Open your workspace" },
  { id: "report", prompt: "Can you find a draft and explain its review or release status?", link: "/workspace", label: "Open your workspace" },
  { id: "switch", prompt: "Can you switch between two fictional businesses and identify which report you are viewing?", link: "/workspace", label: "Open workspace" },
] as const;

export function SelfGuidedReview() {
  const [role, setRole] = useState("");
  const [mode, setMode] = useState<"public" | "workspace">("public");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [issues, setIssues] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [dirty, setDirty] = useState(false);
  const [pendingChange, setPendingChange] = useState<{ field: "role" | "mode"; value: string } | null>(null);
  useReviewExitWarning(dirty);

  function changeReview(field: "role" | "mode", value: string) {
    if (dirty) { setPendingChange({ field, value }); return; }
    applyChange(field, value);
  }
  function applyChange(field: "role" | "mode", value: string) {
    if (field === "role") setRole(value);
    else setMode(value as "public" | "workspace");
    setAnswers({}); setIssues({}); setMessage(""); setDirty(false); setPendingChange(null);
  }

  function downloadReview() {
    const record = { version: 1, type: "self-reported usability", role, mode, responses: answers, issues };
    const url = URL.createObjectURL(new Blob([JSON.stringify(record, null, 2)], { type: "application/json" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "accountiq-self-guided-review.json";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    setMessage("Review downloaded to your device. Nothing was sent to AccountIQ.");
    setDirty(false);
  }

  return <section className={`panel ${styles.review}`} aria-labelledby="self-review-title">
    <h2 id="self-review-title">Try a self-guided review</h2>
    <p>Explore the fictional examples in separate tabs, then record how clear each task felt. Your responses stay on this page until you download them. Do not include personal or client information.</p>
    <form onSubmit={(event) => { event.preventDefault(); downloadReview(); }}>
      <label>Your role
        <select required value={role} onChange={(event) => changeReview("role", event.target.value)}>
          <option value="">Choose a role</option>
          <option value="owner">Business owner</option>
          <option value="adviser">Adviser</option>
          <option value="other">Other</option>
        </select>
      </label>
      <label>Review area
        <select value={mode} onChange={(event) => changeReview("mode", event.target.value)}>
          <option value="public">Public pages and samples</option>
          <option value="workspace">Fictional workspace</option>
        </select>
      </label>
      {pendingChange && <div className="alert alert-warning" role="alert">
        <p>Changing the role or review area clears the current answers. Download your review first if you need a copy.</p>
        <button type="button" className="button button-secondary" onClick={() => applyChange(pendingChange.field, pendingChange.value)}>Discard answers and change</button>
        <button type="button" className="button button-secondary" onClick={() => setPendingChange(null)}>Keep current answers</button>
      </div>}
      {mode === "workspace" ? <div className="field-hint">
        <p>Create a disposable test account and use only the supplied fictional statement. Keep this review tab open while you explore.</p>
        <ol>
          <li>Sign in, then add the fictional statement to a business.</li>
          <li>In your workspace, open the business application to review its figures and try the financial scenario.</li>
          <li>Use Statement and report history to find saved reports. Advisers can add a second fictional business to check switching.</li>
        </ol>
      </div> : null}
      {(mode === "public" ? publicTasks : workspaceTasks.filter((task) => task.id !== "switch" || role === "adviser")).map((task) => <fieldset className={styles.task} key={task.id}>
        <legend>{task.prompt}</legend>
        <p><a href={task.link} target="_blank" rel="noreferrer">{task.label} (new tab)</a></p>
        <label>How did it go?
          <select required value={answers[task.id] ?? ""} onChange={(event) => {
            const value = event.target.value;
            setDirty(true);
            setAnswers({ ...answers, [task.id]: value });
            if (value === "clear") setIssues((current) => {
              const next = { ...current };
              delete next[task.id];
              return next;
            });
            setMessage("");
          }}>
            <option value="">Choose a response</option>
            <option value="clear">Clear to me</option>
            <option value="somewhat">I had some questions</option>
            <option value="unclear">I could not work it out</option>
          </select>
        </label>
        {answers[task.id] && answers[task.id] !== "clear" ? <label>What made this difficult?
          <select required value={issues[task.id] ?? ""} onChange={(event) => {
              setIssues({ ...issues, [task.id]: event.target.value }); setMessage(""); setDirty(true);
          }}>
            <option value="">Choose the main reason</option>
            <option value="navigation">Could not find the next step</option>
            <option value="terminology">Unfamiliar words or labels</option>
            <option value="numbers">Unclear figures or assumptions</option>
            <option value="information">Missing information or instructions</option>
            <option value="error">An error or unexpected behaviour</option>
            <option value="other">Another reason</option>
          </select>
        </label> : null}
      </fieldset>)}
      <button className="button button-primary" type="submit">Download my review</button>
      <p role="status">{message}</p>
    </form>
    <p className="field-hint">This is a self-reported check. Facilitated observations can be recorded separately below.</p>
  </section>;
}
