"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { ApiError, apiFetch } from "@/lib/api-client";
import { workspaceNextStep } from "@/lib/workspace-next-step";
import { BusinessHistory } from "./business-history";
import { CreateBusiness } from "./create-business";
import styles from "./workspace.module.css";

type WorkspaceBusiness = {
  company_id: number;
  name_count?: number;
  business_name: string;
  exchange?: string | null;
  sector: string | null;
  country: string | null;
  document_count: number;
  ready_document_count: number;
  processing_document_count: number;
  failed_document_count: number;
  latest_upload_at: string | null;
  report_count: number;
  processing_report_count?: number;
  latest_report_id: number | null;
  latest_report_type: string | null;
  latest_report_status: string | null;
  latest_report_at: string | null;
  latest_report_purchase_status?: string | null;
  latest_report_delivery_status?: "standard" | "awaiting_review" | "released" | null;
  saved_application_step?: string;
  saved_application_updated_at?: string;
};

const BUSINESS_PAGE_SIZE = 12;
type WorkspacePage = {
  businesses: WorkspaceBusiness[];
  total?: number;
  matching?: number;
  has_processing?: boolean;
  next_offset?: number | null;
};

function workspacePath(search: string, filter: string, sort: string, offset = 0) {
  const params = new URLSearchParams({
    page_size: String(BUSINESS_PAGE_SIZE), offset: String(offset), search, activity: filter, sort,
  });
  return `/wizard/workspace?${params}`;
}

function dateLabel(value: string | null) {
  if (!value) return "";
  const date = new Date(value.includes("T") ? value : `${value.replace(" ", "T")}Z`);
  return Number.isNaN(date.valueOf()) ? "" : new Intl.DateTimeFormat("en-NZ", {
    dateStyle: "medium",
    timeZone: "Pacific/Auckland",
  }).format(date);
}

function reportLabel(type: string | null) {
  return type === "bank_credit_paper" ? "Credit paper" : type === "valuation_advisory" ? "Valuation report" : "Report";
}

function reportStatusLabel(status: string | null) {
  switch (status) {
    case "pending_payment": return "Awaiting payment";
    case "payment_failed": return "Payment not completed";
    case "queued": return "Queued to start";
    case "researching": return "Checking public sources";
    case "generating": return "Building report";
    case "pending": return "Being prepared";
    case "failed": return "Needs attention";
    case "done": return "Ready to read";
    default: return status ? "Status update available" : "";
  }
}

function latestReportStatus(business: WorkspaceBusiness) {
  if (business.latest_report_status === "pending_payment" || business.latest_report_purchase_status === "pending") return "Awaiting payment";
  if (business.latest_report_status === "payment_failed" || ["failed", "expired"].includes(business.latest_report_purchase_status ?? "")) return "Payment not completed";
  if (business.latest_report_status === "failed") return "Needs attention";
  if (business.latest_report_delivery_status === "awaiting_review") return "Awaiting operator review";
  return reportStatusLabel(business.latest_report_status);
}

function hasActiveProcessing(business: WorkspaceBusiness) {
  return business.processing_document_count > 0
    || (business.processing_report_count !== undefined
      ? business.processing_report_count > 0
      : ["queued", "researching", "generating", "pending"].includes(business.latest_report_status ?? ""));
}

export function WorkspaceClient() {
  const router = useRouter();
  const [businesses, setBusinesses] = useState<WorkspaceBusiness[] | null>(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [creatingBusiness, setCreatingBusiness] = useState(false);
  const createButton = useRef<HTMLButtonElement>(null);
  const [deleteCompanyId, setDeleteCompanyId] = useState<number | null>(null);
  const [deleteConfirmation, setDeleteConfirmation] = useState("");
  const [deleteError, setDeleteError] = useState("");
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [deletionNotice, setDeletionNotice] = useState("");
  const [refreshError, setRefreshError] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [sort, setSort] = useState("recent");
  const [querySearch, setQuerySearch] = useState("");
  const [loadedQuery, setLoadedQuery] = useState("");
  const [pageInfo, setPageInfo] = useState<Omit<WorkspacePage, "businesses"> | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [displayLimit, setDisplayLimit] = useState(BUSINESS_PAGE_SIZE);
  const nextBusinessFocus = useRef<number | null>(null);
  const refreshProcessing = useRef<() => void>(() => {});
  const currentQuery = useRef("");
  useEffect(() => {
    currentQuery.current = JSON.stringify([querySearch, filter, sort]);
  }, [querySearch, filter, sort]);
  const processing = pageInfo?.has_processing ?? (businesses ?? []).some(hasActiveProcessing);
  const queryKey = JSON.stringify([querySearch, filter, sort]);
  const updating = businesses !== null && (loadedQuery !== queryKey || search.trim() !== querySearch);

  const nameCounts = new Map<string, number>();
  for (const business of businesses ?? []) {
    const name = business.business_name.trim().toLocaleLowerCase("en-NZ");
    nameCounts.set(name, (nameCounts.get(name) ?? 0) + 1);
  }
  const query = search.trim().toLocaleLowerCase("en-NZ");
  const visibleBusinesses = pageInfo ? (businesses ?? []) : (businesses ?? []).filter((business) => {
    const matchesSearch = !query || [business.business_name, business.sector, business.country]
      .some((value) => value?.toLocaleLowerCase("en-NZ").includes(query));
    const matchesFilter = filter === "all"
      || (filter === "attention" && (business.failed_document_count > 0 || ["failed", "payment_failed"].includes(business.latest_report_status ?? "") || ["failed", "expired"].includes(business.latest_report_purchase_status ?? "")))
      || (filter === "processing" && hasActiveProcessing(business))
      || (filter === "saved" && Boolean(business.saved_application_step));
    return matchesSearch && matchesFilter;
  });
  if (!pageInfo && sort === "name") visibleBusinesses.sort((a, b) => a.business_name.localeCompare(b.business_name, "en-NZ"));

  useEffect(() => {
    if (nextBusinessFocus.current === null) return;
    document.getElementById(`workspace-business-${nextBusinessFocus.current}`)?.focus();
    nextBusinessFocus.current = null;
  }, [displayLimit]);

  function closeDeleteConfirmation() {
    setDeleteCompanyId(null);
    setDeleteConfirmation("");
    setDeleteError("");
  }

  function returnToLoadedResults() {
    if (!loadedQuery) return;
    const [previousSearch, previousFilter, previousSort] = JSON.parse(loadedQuery) as [string, string, string];
    setSearch(previousSearch);
    setQuerySearch(previousSearch);
    setFilter(previousFilter);
    setSort(previousSort);
    setDisplayLimit(BUSINESS_PAGE_SIZE);
    setError("");
    closeDeleteConfirmation();
  }

  useEffect(() => {
    const timer = setTimeout(() => setQuerySearch(search.trim()), 250);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => {
    const controller = new AbortController();
    apiFetch<WorkspacePage>(workspacePath(querySearch, filter, sort), { signal: controller.signal })
      .then((result) => {
        if (!controller.signal.aborted) {
          setBusinesses(result.businesses);
          setPageInfo(result.total === undefined ? null : result);
          setLoadedQuery(JSON.stringify([querySearch, filter, sort]));
          setError("");
        }
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login");
          return;
        }
        setError(err instanceof Error ? err.message : "We could not load your businesses.");
      });
    return () => controller.abort();
  }, [retry, router, querySearch, filter, sort]);

  useEffect(() => {
    if (!processing || deleteBusy || loadingMore) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    let inFlight = false;
    const schedule = () => { clearTimeout(timer); timer = setTimeout(() => void refresh(), 5000); };
    async function refresh() {
      if (controller.signal.aborted || inFlight) return;
      if (document.hidden) { schedule(); return; }
      inFlight = true;
      clearTimeout(timer);
      try {
        let result = await apiFetch<WorkspacePage>(workspacePath(querySearch, filter, sort), { signal: controller.signal });
        const refreshed = [...result.businesses];
        const firstPage = result;
        while (result.next_offset != null && refreshed.length < displayLimit) {
          result = await apiFetch<WorkspacePage>(workspacePath(querySearch, filter, sort, result.next_offset), { signal: controller.signal });
          if (!result.businesses.length) break;
          refreshed.push(...result.businesses);
        }
        if (controller.signal.aborted) return;
        setBusinesses(refreshed);
        setPageInfo(firstPage.total === undefined ? null : { ...firstPage, next_offset: result.next_offset });
        setRefreshError("");
      } catch (err: unknown) {
        if (controller.signal.aborted) return;
        if (err instanceof ApiError && err.status === 401) { router.replace("/login"); return; }
        setRefreshError("Status could not be refreshed. AccountIQ will try again while processing continues.");
      } finally {
        inFlight = false;
      }
      if (!controller.signal.aborted) schedule();
    }
    const resume = () => { if (!document.hidden) void refresh(); };
    refreshProcessing.current = resume;
    document.addEventListener("visibilitychange", resume);
    window.addEventListener("focus", resume);
    schedule();
    return () => {
      controller.abort(); clearTimeout(timer);
      refreshProcessing.current = () => {};
      document.removeEventListener("visibilitychange", resume);
      window.removeEventListener("focus", resume);
    };
  }, [processing, deleteBusy, loadingMore, retry, router, querySearch, filter, sort, displayLimit]);

  async function showMore() {
    if (loadingMore) return;
    if (!pageInfo || pageInfo.next_offset == null) {
      nextBusinessFocus.current = visibleBusinesses[displayLimit]?.company_id ?? null;
      setDisplayLimit((limit) => limit + BUSINESS_PAGE_SIZE);
      return;
    }
    setLoadingMore(true);
    setRefreshError("");
    const requestQuery = currentQuery.current;
    try {
      const result = await apiFetch<WorkspacePage>(workspacePath(querySearch, filter, sort, pageInfo.next_offset));
      if (requestQuery !== currentQuery.current) return;
      nextBusinessFocus.current = result.businesses[0]?.company_id ?? null;
      setBusinesses((current) => [...(current ?? []), ...result.businesses]);
      setPageInfo(result);
      setDisplayLimit((limit) => limit + BUSINESS_PAGE_SIZE);
    } catch {
      if (requestQuery === currentQuery.current) setRefreshError("More businesses could not be loaded. Please try again.");
    } finally {
      setLoadingMore(false);
    }
  }

  async function deleteBusiness(event: FormEvent<HTMLFormElement>, business: WorkspaceBusiness) {
    event.preventDefault();
    if (deleteConfirmation !== business.business_name || deleteBusy) return;
    setDeleteBusy(true);
    setDeleteError("");
    setDeletionNotice("");
    try {
      const response = await apiFetch<{
        deleted: boolean;
        active_store_cleanup_complete: boolean;
        backup_copies_removed: boolean;
        downloaded_or_delivered_copies_removed: boolean;
      }>(`/wizard/company/${business.company_id}`, {
        method: "DELETE",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirm_business_name: deleteConfirmation }),
      });
      if (!response.deleted) throw new Error("AccountIQ could not confirm the deletion.");
      setBusinesses((current) => current?.filter((item) => item.company_id !== business.company_id) ?? null);
      if (pageInfo) { setDisplayLimit(BUSINESS_PAGE_SIZE); setRetry((value) => value + 1); }
      setDeleteCompanyId(null);
      setDeleteConfirmation("");
      setDeletionNotice(response.active_store_cleanup_complete
        ? `${business.business_name} and its active AccountIQ records were removed. A minimal deletion log remains; backup archives and reports already downloaded or delivered are not removed.`
        : `${business.business_name} was removed from the active workspace, but storage cleanup needs operator review. Backup archives and reports already downloaded or delivered are not removed.`);
    } catch (err: unknown) {
      setDeleteError(err instanceof Error ? err.message : "AccountIQ could not remove this business. Please try again.");
    } finally {
      setDeleteBusy(false);
    }
  }

  return <main className={`shell ${styles.shell}`}>
    <section className={`panel ${styles.headingPanel}`}>
      <div>
        <span className="eyebrow">Your account workspace</span>
        <h1>Your businesses &amp; clients</h1>
        <p>Find each business’s statements and latest report in one place. Advisers can use this view to keep separate client work organised under their account.</p>
        <p className={styles.muted}>Client records are private to this account. This workspace does not share files with a business owner or other adviser.</p>
      </div>
      <div className={styles.headingActions}>
        <button ref={createButton} type="button" className={`button button-primary ${styles.action}`}
          aria-expanded={creatingBusiness} onClick={() => {
            if (creatingBusiness) document.getElementById("new-business-name")?.focus();
            else setCreatingBusiness(true);
          }}>Add a business</button>
        <Link className={`button button-secondary ${styles.action}`} href="/wizard?new_application=true">Add a business or statements</Link>
        <Link className={`button button-secondary ${styles.action}`} href="/account">My reports</Link>
        <Link className={`button button-secondary ${styles.action}`} href="/guide">Owner and adviser guide</Link>
      </div>
    </section>

    {creatingBusiness && <CreateBusiness onClose={() => {
      setCreatingBusiness(false);
      requestAnimationFrame(() => createButton.current?.focus());
    }} onOpen={(id) => router.push(`/workspace/${id}/profile`)} />}

    {error ? <section className="alert alert-error" role="alert">
      <p>{businesses ? "We could not update the business results." : "We could not load your businesses."} {error}</p>
      {businesses && updating && <p>Results for the current search are unavailable. Try again or clear your search and filters.</p>}
      <button className="button button-secondary" type="button" onClick={() => {
        setError(""); setRetry((value) => value + 1);
      }}>Try again</button>
      {businesses && updating && loadedQuery && <button className="button button-secondary" type="button"
        onClick={returnToLoadedResults}>Return to previous results</button>}
    </section> : null}

    {deletionNotice ? <section className="alert alert-info" role="status">{deletionNotice}</section> : null}
    {refreshError ? <p className="alert alert-info" role="status">{refreshError}</p> : null}
    {processing && !refreshError ? <p className={styles.muted}>Processing status refreshes automatically while this page is open.</p> : null}
    {processing && <button type="button" className="button button-secondary" onClick={() => refreshProcessing.current()}>
      Refresh processing status
    </button>}

    {businesses === null && !error ? <section className="panel" role="status">Loading your businesses…</section> : null}
    {updating && !error && <p role="status">Updating business results…</p>}

    {businesses?.length === 0 && (pageInfo?.total ?? 0) === 0 ? <section className={`panel ${styles.empty}`}>
      <h2>No businesses yet</h2>
      <p>Add a business profile now, or upload statements to prepare your first report. You can add more files later.</p>
      <Link className={`button button-primary ${styles.action}`} href="/wizard?new_application=true">Prepare your first report</Link>
    </section> : null}

    {businesses && ((pageInfo?.total ?? businesses.length) > 1 || search || filter !== "all" || sort !== "recent") && <section className={`panel ${styles.filters}`} aria-label="Find a business">
      <div className={styles.filterGrid}>
        <label>Search businesses or clients
          <input type="search" value={search} placeholder="Name, sector or country" onChange={(event) => {
            setSearch(event.target.value); setDisplayLimit(BUSINESS_PAGE_SIZE); closeDeleteConfirmation();
          }} />
        </label>
        <label>Filter by activity
          <select value={filter} onChange={(event) => { setFilter(event.target.value); setDisplayLimit(BUSINESS_PAGE_SIZE); closeDeleteConfirmation(); }}>
            <option value="all">All businesses</option>
            <option value="attention">Needs attention</option>
            <option value="processing">Being processed</option>
            <option value="saved">Saved applications</option>
          </select>
        </label>
        <label>Sort businesses
          <select value={sort} onChange={(event) => { setSort(event.target.value); setDisplayLimit(BUSINESS_PAGE_SIZE); closeDeleteConfirmation(); }}>
            <option value="recent">Recent activity</option>
            <option value="name">Name A–Z</option>
          </select>
        </label>
      </div>
      {!updating && <p role="status">Showing {Math.min(displayLimit, visibleBusinesses.length)} of {pageInfo?.total ?? businesses.length} businesses{(pageInfo?.matching ?? visibleBusinesses.length) !== (pageInfo?.total ?? businesses.length) ? ` · ${pageInfo?.matching ?? visibleBusinesses.length} match your filters` : ""}.</p>}
      {visibleBusinesses.length > 0 && (search || filter !== "all" || sort !== "recent") && <button className="button button-secondary" type="button" onClick={() => {
        setSearch(""); setFilter("all"); setSort("recent"); setDisplayLimit(BUSINESS_PAGE_SIZE); closeDeleteConfirmation();
      }}>Clear search and filters</button>}
    </section>}

    {!updating && (pageInfo?.total ?? businesses?.length ?? 0) > 0 && visibleBusinesses.length === 0 ? <section className={`panel ${styles.empty}`}>
      <h2>No matching businesses</h2>
      <p>Change the search or activity filter to see more businesses.</p>
      <button className="button button-secondary" type="button" onClick={() => {
        setSearch(""); setFilter("all"); setSort("recent"); setDisplayLimit(BUSINESS_PAGE_SIZE); closeDeleteConfirmation();
      }}>Clear search and filters</button>
    </section> : null}

    {!updating && visibleBusinesses.length ? <section className={styles.businesses} aria-label="Businesses and clients">
      {visibleBusinesses.slice(0, displayLimit).map((business) => {
        const duplicateName = (business.name_count ?? nameCounts.get(business.business_name.trim().toLocaleLowerCase("en-NZ")) ?? 0) > 1;
        const latestReportReady = latestReportStatus(business) === "Ready to read" && business.latest_report_id !== null;
        const nextStep = workspaceNextStep(business);
        const actionStyle = (recommended: boolean) => `button ${recommended ? "button-primary" : "button-secondary"} ${styles.action}`;
        const uploadDate = dateLabel(business.latest_upload_at);
        const reportDate = dateLabel(business.latest_report_at);
        const applicationDate = dateLabel(business.saved_application_updated_at ?? null);
        return <article className={`panel ${styles.business}`} key={business.company_id} id={`workspace-business-${business.company_id}`} tabIndex={-1} aria-label={business.business_name}>
          <div className={styles.businessTitle}>
            <div>
              <h2>{business.business_name}</h2>
              <p>{[business.sector, business.country].filter(Boolean).join(" · ") || "Business profile not added"}</p>
              {duplicateName && <p>Business reference #{business.company_id}{business.exchange ? ` · ${business.exchange}` : ""}</p>}
            </div>
            <span className={`status-pill status-${business.failed_document_count ? "failed" : business.processing_document_count ? "processing" : "done"}`}>
              {business.document_count} {business.document_count === 1 ? "statement" : "statements"}
            </span>
          </div>

          <ul className={styles.stats} aria-label={`${business.business_name} file and report status`}>
            <li><strong>{business.ready_document_count}</strong><span>ready to use</span></li>
            {business.processing_document_count ? <li><strong>{business.processing_document_count}</strong><span>still processing</span></li> : null}
            {business.failed_document_count ? <li><strong>{business.failed_document_count}</strong><span>need attention</span></li> : null}
            <li><strong>{business.report_count}</strong><span>{business.report_count === 1 ? "report" : "reports"}</span></li>
            {Boolean(business.processing_report_count) && <li><strong>{business.processing_report_count}</strong><span>being prepared</span></li>}
          </ul>

          <p className={styles.dates}>
            {uploadDate ? `Latest statement added ${uploadDate}.` : "No statement date available."}
            {reportDate ? ` Latest report ${reportDate}.` : ""}
            {business.saved_application_step ? ` Application in progress${applicationDate ? `, last saved ${applicationDate}` : ""}.` : ""}
          </p>

          {business.processing_document_count ? <p className="alert alert-info">{business.processing_document_count} file{business.processing_document_count === 1 ? " is" : "s are"} still being read. Only completed statements are used. This workspace updates when processing finishes.</p> : null}
          {business.failed_document_count ? <p className="alert alert-info">{business.failed_document_count} file{business.failed_document_count === 1 ? " needs" : "s need"} attention. Failed files are not included when using saved statements.</p> : null}
          {Boolean(business.processing_report_count) && <p className="alert alert-info">
            {business.processing_report_count} report{business.processing_report_count === 1 ? " is" : "s are"} being prepared. Open statement and report history to see each status.
          </p>}

          <div className={styles.nextStep}>
            <strong>Suggested next step</strong>
            <p>{nextStep.guidance}</p>
          </div>

          <div className={styles.actions}>
            {business.ready_document_count > 0 ? <Link className={actionStyle(nextStep.action === "resume" || nextStep.action === "review")} href={`/wizard?company_id=${business.company_id}`}>
              {business.saved_application_step ? "Resume saved application" : "Use ready statements"}
            </Link> : <span className={`button button-secondary ${styles.action} ${styles.disabledAction}`} aria-disabled="true">No completed statements yet</span>}
            <Link className={actionStyle(nextStep.action === "statements")} href={`/wizard?company_id=${business.company_id}&add_statements=true`}>
              Add statements
            </Link>
            <Link className={`button button-secondary ${styles.action}`} href={`/workspace/${business.company_id}/profile`}>
              Business profile
            </Link>
            {latestReportReady ? <Link className={actionStyle(nextStep.action === "report")} href={`/reports/${business.latest_report_id}`}>
              Open latest {reportLabel(business.latest_report_type).toLowerCase()}
            </Link> : business.latest_report_id !== null ? <Link className={actionStyle(nextStep.action === "status")} href={`/reports/${business.latest_report_id}`}>
              View latest report status · {latestReportStatus(business)}
            </Link> : business.latest_report_status ? <span className={styles.muted}>
              Latest {reportLabel(business.latest_report_type).toLowerCase()}: {latestReportStatus(business)}
            </span> : null}
          </div>

          <BusinessHistory companyId={business.company_id} businessName={business.business_name} />

          {deleteCompanyId === business.company_id ? <section className={styles.deletePanel} aria-labelledby={`delete-business-${business.company_id}`}>
            <h3 id={`delete-business-${business.company_id}`}>Delete this business and its AccountIQ records</h3>
            <p>This permanently removes its statements, extracted financial data, saved applications, reports and stored report files from the active AccountIQ workspace. A minimal deletion log remains. Separate backups and reports already downloaded or delivered are not removed. This cannot be undone.</p>
            <p>Deletion pauses while statements or reports are processing. Paid or released work needs an operator to review record-retention requirements.</p>
            {deleteError ? <p className="alert alert-error" role="alert">{deleteError}</p> : null}
            <form className={styles.deleteForm} onSubmit={(event) => void deleteBusiness(event, business)}>
              <label htmlFor={`delete-confirmation-${business.company_id}`}>
                Type <strong>{business.business_name}</strong> to confirm
              </label>
              <input
                autoComplete="off"
                id={`delete-confirmation-${business.company_id}`}
                onChange={(event) => setDeleteConfirmation(event.target.value)}
                value={deleteConfirmation}
              />
              <div className={styles.deleteActions}>
                <button className="button button-danger" disabled={deleteBusy || deleteConfirmation !== business.business_name} type="submit">
                  {deleteBusy ? "Removing business…" : "Permanently delete business data"}
                </button>
                <button className="button button-secondary" disabled={deleteBusy} onClick={() => {
                  setDeleteCompanyId(null);
                  setDeleteConfirmation("");
                  setDeleteError("");
                }} type="button">Cancel</button>
              </div>
            </form>
          </section> : <button className={`button button-secondary ${styles.deleteTrigger}`} onClick={() => {
            setDeleteCompanyId(business.company_id);
            setDeleteConfirmation("");
            setDeleteError("");
          }} type="button">Delete business data</button>}
        </article>;
      })}
    </section> : null}
    {!updating && (pageInfo ? pageInfo.next_offset != null : visibleBusinesses.length > displayLimit) && <button
      className="button button-secondary" type="button" disabled={loadingMore} onClick={() => void showMore()}>
      {loadingMore ? "Loading businesses…" : "Show more businesses"}
    </button>}
  </main>;
}
