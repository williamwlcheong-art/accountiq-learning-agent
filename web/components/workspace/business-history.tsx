"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { apiFetch } from "@/lib/api-client";
import styles from "./workspace.module.css";

type Statement = { id: number; filename: string; extraction_status: string; created_at: string };
type Report = {
  id: number;
  report_type: string;
  status: string;
  created_at: string;
  purchase_status: string | null;
  delivery_status: "standard" | "awaiting_review" | "released";
};
type HistoryPage = {
  company_id: number;
  business_name: string;
  documents: Statement[] | null;
  reports: Report[];
  next_before_report_id: number | null;
};

async function refreshHistoryPages(companyId: number, oldestLoaded?: number, signal?: AbortSignal): Promise<HistoryPage> {
  let page = await apiFetch<HistoryPage>(`/wizard/company/${companyId}/history`, { signal });
  const refreshed = { ...page, reports: [...page.reports] };
  while (page.next_before_report_id && oldestLoaded !== undefined && page.next_before_report_id > oldestLoaded) {
    page = await apiFetch<HistoryPage>(`/wizard/company/${companyId}/history?before_report_id=${page.next_before_report_id}`, { signal });
    refreshed.reports.push(...page.reports);
    refreshed.next_before_report_id = page.next_before_report_id;
  }
  return refreshed;
}

function dateLabel(value: string) {
  const date = new Date(value.includes("T") ? value : `${value.replace(" ", "T")}Z`);
  return Number.isNaN(date.valueOf()) ? "Date unavailable" : new Intl.DateTimeFormat("en-NZ", {
    dateStyle: "medium", timeZone: "Pacific/Auckland",
  }).format(date);
}

function statementStatus(status: string) {
  if (status === "done") return "Read · review before use";
  if (status === "pending" || status === "processing") return "Being read";
  if (status === "failed") return "Needs attention";
  return "Status unavailable";
}

function reportStatus(report: Report) {
  if (report.status === "pending_payment" || report.purchase_status === "pending") return "Awaiting payment";
  if (report.status === "payment_failed" || report.purchase_status === "failed" || report.purchase_status === "expired") return "Payment not completed";
  if (report.status === "failed") return "Needs attention";
  if (report.delivery_status === "awaiting_review") return "Awaiting operator review";
  if (report.status === "done") return "Ready to read";
  return "Being prepared";
}

export function BusinessHistory({ companyId, businessName }: { companyId: number; businessName: string }) {
  const [history, setHistory] = useState<HistoryPage | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [failedCursor, setFailedCursor] = useState<number | null>(null);
  const [open, setOpen] = useState(false);
  const [refreshError, setRefreshError] = useState("");

  useEffect(() => {
    if (!open || !history || loading) return;
    const processing = history.documents?.some((item) => ["pending", "processing"].includes(item.extraction_status))
      || history.reports.some((item) => ["pending", "queued", "researching", "generating"].includes(item.status));
    if (!processing) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function refresh() {
      if (document.hidden) { timer = setTimeout(() => void refresh(), 5000); return; }
      try {
        const refreshed = await refreshHistoryPages(companyId, history?.reports.at(-1)?.id, controller.signal);
        if (controller.signal.aborted) return;
        setRefreshError("");
        setHistory(refreshed);
      } catch {
        if (controller.signal.aborted) return;
        setRefreshError("History could not be refreshed. AccountIQ will try again while this section is open.");
        timer = setTimeout(() => void refresh(), 5000);
      }
    }
    timer = setTimeout(() => void refresh(), 5000);
    return () => { controller.abort(); clearTimeout(timer); };
  }, [open, history, loading, companyId]);

  async function load(cursor: number | null = null) {
    if (loading) return;
    setLoading(true);
    setError("");
    setRefreshError("");
    setFailedCursor(cursor);
    try {
      const page = await apiFetch<HistoryPage>(`/wizard/company/${companyId}/history${cursor ? `?before_report_id=${cursor}` : ""}`);
      setHistory((previous) => cursor && previous
        ? { ...previous, reports: [...previous.reports, ...page.reports], next_before_report_id: page.next_before_report_id }
        : page);
    } catch {
      setError("We could not load this business’s history. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function refreshAll() {
    if (loading) return;
    setLoading(true);
    setError("");
    setRefreshError("");
    setFailedCursor(null);
    try {
      setHistory(await refreshHistoryPages(companyId, history?.reports.at(-1)?.id));
    } catch {
      setRefreshError("History could not be refreshed. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return <details className={styles.history} onToggle={(event) => {
    setOpen(event.currentTarget.open);
    if (event.currentTarget.open && !history && !loading && !error) void load();
  }}>
    <summary>Statement and report history</summary>
    <div className={styles.historyContent} aria-label={`${businessName} history`}>
      {loading && <p role="status">Loading history…</p>}
      {refreshError && open && <div role="status"><p>{refreshError}</p>
        <button className="button button-secondary" type="button" onClick={() => void refreshAll()}>Retry refresh now</button>
      </div>}
      {error && <div className="alert alert-error" role="alert"><p>{error}</p>
        <button className="button button-secondary" type="button" onClick={() => void load(failedCursor)}>Try again</button>
      </div>}
      {history && <>
        <button className="button button-secondary" type="button" disabled={loading} onClick={() => void refreshAll()}>Refresh history</button>
        <h3>Statements</h3>
        {history.documents?.length ? <ul className={styles.historyList}>
          {history.documents.map((document) => <li key={document.id}>
            <a href={`/api/backend/wizard/document/${document.id}/source`} target="_blank" rel="noreferrer">{document.filename} <span>(open source)</span></a>
            <small>{statementStatus(document.extraction_status)} · Added {dateLabel(document.created_at)}</small>
            {document.extraction_status === "failed" && <Link href={`/workspace/statements/${document.id}/recovery`}>Review recovery options</Link>}
          </li>)}
        </ul> : <p>No statements are available for this business.</p>}
        {history.documents?.some((document) => document.extraction_status === "done") && <>
          <p>Check the extracted figures and reporting periods before preparing a report.</p>
          <Link className="button button-secondary" href={`/wizard?company_id=${companyId}&review_figures=true`}>Review business figures</Link>
        </>}
        <h3>Reports</h3>
        {history.reports.length ? <ul className={styles.historyList}>
          {history.reports.map((report) => {
            const label = report.report_type === "bank_credit_paper" ? "Credit paper" : report.report_type === "valuation_advisory" ? "Valuation report" : "Report";
            const ready = reportStatus(report) === "Ready to read";
            return <li key={report.id}>
              <Link href={`/reports/${report.id}`}>{label} · {ready ? "Open report" : "View status"} · {dateLabel(report.created_at)}</Link>
              <small>{reportStatus(report)}</small>
            </li>;
          })}
        </ul> : <p>No reports have been started for this business.</p>}
        {history.next_before_report_id && <button className="button button-secondary" type="button" disabled={loading}
          onClick={() => void load(history.next_before_report_id)}>Load older reports</button>}
      </>}
    </div>
  </details>;
}
