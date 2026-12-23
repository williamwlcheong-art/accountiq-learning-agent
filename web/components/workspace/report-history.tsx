"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { apiFetch } from "@/lib/api-client";

export type HistoryReport = {
  id: number; company_id: number; business_name: string; report_type: string; status: string;
  created_at: string; purchase_status: string | null;
  delivery_status: "standard" | "awaiting_review" | "released";
};
export type ReportHistoryPage = { reports: HistoryReport[]; next_before_report_id: number | null };
type CreditSection = { headers: string[]; rows: string[][] };
type Comparison = { business_name: string; report_type?: string; reports: { id: number; created_at: string; rows?: Record<string, string[]>;
  credit_sections?: { screening: CreditSection; facility: CreditSection };
  requested_valuation_date?: string | null; purpose?: string | null; demo: boolean }[];
  equity_change_nzd: Record<string, number | null> | null };
const comparisonScenarios = ["DCF - low valuation", "DCF - midpoint", "DCF - high valuation", "Multiples - low", "Multiples - midpoint", "Multiples - high"];
const comparisonColumns = ["Scenario / input", "Enterprise value", "Equity before discount", "Marketability discount", "Indicated equity value"];

function statusLabel(report: HistoryReport) {
  if (report.status === "pending_payment" || report.purchase_status === "pending") return "Awaiting payment";
  if (report.status === "payment_failed" || report.purchase_status === "failed" || report.purchase_status === "expired") return "Payment not completed";
  if (report.status === "failed") return "Needs attention";
  if (report.delivery_status === "awaiting_review") return report.purchase_status === "paid"
    ? "Paid · awaiting professional review" : "Awaiting operator review";
  if (report.status === "done") return "Ready to read";
  return "Being prepared";
}

function dateLabel(value: string) {
  const date = new Date(value.includes("T") ? value : `${value.replace(" ", "T")}Z`);
  return Number.isNaN(date.valueOf()) ? "Date unavailable" : new Intl.DateTimeFormat("en-NZ", {
    dateStyle: "medium", timeZone: "Pacific/Auckland",
  }).format(date);
}

function reportLabel(type: string) {
  return type === "bank_credit_paper" ? "Credit paper" : type === "valuation_advisory" ? "Valuation report" : "Report";
}

function changeLabel(value: number | null | undefined) {
  if (value == null) return "Unavailable";
  const amount = `NZ$${Math.abs(value).toLocaleString("en-NZ")}`;
  return value < 0 ? `−${amount}` : value > 0 ? `+${amount}` : amount;
}

function CreditComparison({ comparison }: { comparison: Comparison }) {
  return <>
    <p>Figures and explanations are shown as published. Check source periods, facility structure and assumptions in each paper. Gross screening limits are not additional borrowing capacity or credit approval.</p>
    {(["screening", "facility"] as const).map((section) => {
      const labels = Array.from(new Set(comparison.reports.flatMap((report) =>
        report.credit_sections?.[section].rows.map((row) => row[0]) ?? [])));
      const title = section === "screening" ? "Credit screening figures" : "Facility terms";
      return <div key={section}>
        <h4>{title}</h4>
        <div className="report-table-wrap financial-table-scroll" role="region" aria-label={title} tabIndex={0}>
          <table><thead><tr><th scope="col">Item</th>{comparison.reports.map((report) =>
            <th scope="col" key={report.id}><Link href={`/reports/${report.id}`}>Report #{report.id}</Link>
              <p>Created {dateLabel(report.created_at)}</p>{report.demo && <p>Demonstration report</p>}</th>)}</tr></thead>
            <tbody>{labels.map((label) => <tr key={label}><th scope="row">{label}</th>
              {comparison.reports.map((report) => {
                const schedule = report.credit_sections?.[section];
                const row = schedule?.rows.find((item) => item[0] === label);
                return <td key={report.id}>{row && schedule ? <dl>{row.slice(1).map((value, index) =>
                  <div key={index}><dt>{schedule.headers[index + 1]}</dt><dd>{value}</dd></div>)}</dl> : "Not recorded"}</td>;
              })}</tr>)}</tbody>
          </table>
        </div>
      </div>;
    })}
  </>;
}

export function ReportHistory({ initial }: { initial: ReportHistoryPage | null }) {
  const [page, setPage] = useState(initial);
  const [search, setSearch] = useState("");
  const [type, setType] = useState("all");
  const [applied, setApplied] = useState({ search: "", type: "all" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(initial ? "" : "Report history could not be loaded. Please try again.");
  const [selected, setSelected] = useState<HistoryReport[]>([]);
  const [comparison, setComparison] = useState<Comparison | null>(null);
  const [comparisonError, setComparisonError] = useState("");
  const [comparing, setComparing] = useState(false);

  function selectReport(report: HistoryReport) {
    setSelected((current) => {
      if (current.some((item) => item.id === report.id)) return current.filter((item) => item.id !== report.id);
      if (current.length >= 2 || (current.length && (current[0].company_id !== report.company_id
        || current[0].report_type !== report.report_type))) return current;
      return [...current, report];
    });
    setComparison(null);
    setComparisonError("");
  }

  async function compare() {
    if (selected.length !== 2) return;
    setComparing(true);
    setComparison(null);
    setComparisonError("");
    try {
      setComparison(await apiFetch<Comparison>(`/wizard/report-comparison?first=${selected[0].id}&second=${selected[1].id}`));
    } catch {
      setComparisonError("These reports could not be compared. Choose two available reports of the same type for the same business with complete published schedules.");
    } finally { setComparing(false); }
  }

  async function load(filters: typeof applied, cursor: number | null = null) {
    if (busy) return;
    setBusy(true);
    setError("");
    const query = new URLSearchParams({ search: filters.search.trim(), report_type: filters.type });
    if (cursor !== null) query.set("before_report_id", String(cursor));
    try {
      const next = await apiFetch<ReportHistoryPage>(`/wizard/report-history?${query}`);
      setPage((current) => cursor === null ? next : { ...next, reports: [...(current?.reports ?? []), ...next.reports] });
      setApplied(filters);
    } catch {
      setError("Report history could not be updated. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  function apply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void load({ search, type });
  }

  return <section className="panel" aria-labelledby="my-report-history">
    <h2 id="my-report-history">My reports</h2>
    <p>Find reports across your businesses and check their review status. Downloads depend on the report’s release status.</p>
    <Link className="button button-primary" href="/wizard">Prepare a report</Link>
    <form onSubmit={apply}>
      <label>Search business or report number
        <input type="search" maxLength={120} value={search} placeholder="Business name or #123"
          onChange={(event) => setSearch(event.target.value)} />
      </label>
      <label>Report type
        <select value={type} onChange={(event) => setType(event.target.value)}>
          <option value="all">All report types</option>
          <option value="valuation_advisory">Valuation reports</option>
          <option value="bank_credit_paper">Credit papers</option>
        </select>
      </label>
      <button type="submit" className="button button-secondary" disabled={busy}>Apply report filters</button>
      <button type="button" className="button button-secondary" disabled={busy} onClick={() => {
        setSearch(""); setType("all"); void load({ search: "", type: "all" });
      }}>Clear report filters</button>
    </form>
    {error && <p className="alert alert-error" role="alert">{error}</p>}
    {busy && <p role="status">Loading report history…</p>}
    {page && (page.reports.length ? <ul className="detail-list">{page.reports.map((report) => <li key={report.id}>
      <Link href={`/reports/${report.id}`}>{report.business_name} — {reportLabel(report.report_type)} #{report.id}</Link>
      <p>{dateLabel(report.created_at)} · {statusLabel(report)}</p>
      {["valuation_advisory", "bank_credit_paper"].includes(report.report_type) && statusLabel(report) === "Ready to read" &&
        <label><input type="checkbox" checked={selected.some((item) => item.id === report.id)}
          disabled={comparing || (!selected.some((item) => item.id === report.id)
            && (selected.length === 2 || (selected.length > 0 && (selected[0].company_id !== report.company_id
              || selected[0].report_type !== report.report_type))))}
          onChange={() => selectReport(report)} /> Select report #{report.id} for comparison</label>}
    </li>)}</ul> : <p>{applied.search || applied.type !== "all"
      ? "No reports match these filters." : "Your reports will appear here as soon as preparation starts."}</p>)}
    {page?.next_before_report_id != null && <button type="button" className="button button-secondary" disabled={busy}
      onClick={() => void load(applied, page.next_before_report_id)}>Load older reports</button>}
    <button type="button" className="button button-secondary" disabled={busy}
      onClick={() => void load(applied)}>Refresh report history</button>
    <section aria-labelledby="compare-reports-heading">
      <h3 id="compare-reports-heading">Compare reports</h3>
      <p>Select two available reports of the same type for the same business above. Values are shown as published. Check dates, currencies and assumptions before interpreting differences.</p>
      {selected.length > 0 && <div aria-label="Selected reports" role="region">
        <p>Selected {selected.length} of 2 for {selected[0].business_name}. Only reports for this business can be selected.</p>
        <ol>{selected.map((report, index) => <li key={report.id}>
          Report {index + 1} · <Link href={`/reports/${report.id}`}>#{report.id}</Link> · {dateLabel(report.created_at)}
          <button type="button" className="button button-secondary" disabled={comparing}
            onClick={() => selectReport(report)}>Remove report #{report.id}</button>
        </li>)}</ol>
        <p>{selected[0].report_type === "valuation_advisory"
          ? "Changes are calculated as report 2 minus report 1."
          : "Credit schedules are shown side by side without calculating changes."}</p>
      </div>}
      <button type="button" className="button button-secondary" disabled={selected.length !== 2 || comparing} onClick={() => void compare()}>
        {comparing ? "Loading comparison…" : "Compare selected reports"}</button>
      <button type="button" className="button button-secondary" disabled={comparing || !selected.length} onClick={() => {
        setSelected([]); setComparison(null); setComparisonError("");
      }}>Clear selection</button>
      {comparisonError && <p role="alert">{comparisonError}</p>}
      {comparison?.report_type === "bank_credit_paper" && <CreditComparison comparison={comparison} />}
      {comparison && comparison.report_type !== "bank_credit_paper" && <div>
        <h4>{comparison.business_name}</h4>
        <p>{comparison.equity_change_nzd
          ? `Equity change is report #${comparison.reports[1].id} minus report #${comparison.reports[0].id}, using the displayed rounded values. Differences can reflect changed dates, assumptions or methods.`
          : "Equity change is unavailable unless both reports disclose NZD and share the same demonstration status."}</p>
        <div className="report-table-wrap financial-table-scroll" role="region" aria-label="Valuation report comparison" tabIndex={0}><table><thead><tr><th scope="col">Method / scenario</th>
          {comparison.reports.map((report) => <th scope="col" key={report.id}>
            <Link href={`/reports/${report.id}`}>Report #{report.id}</Link>
            <p>Created {dateLabel(report.created_at)}</p>
            <p>Requested valuation date {report.requested_valuation_date || "not recorded"}</p>
            <p>Purpose {report.purpose || "not recorded"}</p>
            {report.demo && <p>Demonstration report</p>}
          </th>)}
          {comparison.equity_change_nzd && <th scope="col">Equity change · NZD</th>}
        </tr></thead><tbody>{comparisonScenarios.map((scenario) => <tr key={scenario}><th scope="row">{scenario}</th>
          {comparison.reports.map((report) => <td key={report.id}><dl>
            {report.rows?.[scenario]?.map((value, index) => <div key={index}><dt>{comparisonColumns[index]}</dt><dd>{value}</dd></div>)}
          </dl></td>)}
          {comparison.equity_change_nzd && <td>{changeLabel(comparison.equity_change_nzd[scenario])}</td>}
        </tr>)}</tbody></table></div>
      </div>}
    </section>
  </section>;
}
