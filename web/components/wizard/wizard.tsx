"use client";

import { ChangeEvent, DragEvent, useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

import { LogoutButton } from "@/components/auth/logout-button";
import { IntakeForm, type IntakeDraft } from "@/components/wizard/intake-form";
import { AdaptiveInterview } from "@/components/wizard/adaptive-interview";
import { ReportStatusCard } from "@/components/wizard/report-status-card";
import { ExtractionReview } from "@/components/wizard/extraction-review";
import { FinancialSnapshot, type FinancialRow } from "@/components/wizard/financial-snapshot";
import type { FinancialScenarioDraft } from "@/components/wizard/financial-scenario";
import {
  ReportTypePicker,
  SELF_SERVE_REPORT_TYPE,
  type ReportReadiness,
  type WizardReportType,
} from "@/components/wizard/report-type-picker";
import { ApiError, apiFetch, postForm, postJson } from "@/lib/api-client";
import { describeReadinessIssues, readinessIssueGuidance } from "@/lib/report-readiness";
import { selectFinancialReviewSources } from "@/lib/financial-source-selection";
import {
  FINANCIAL_FILE_ACCEPT,
  formatFinancialUploadSize,
  MAX_FINANCIAL_FILE_BYTES,
  validateFinancialFiles,
} from "@/lib/upload-files";
import type { CurrentUser } from "@/types/domain";

type WizardStep = "upload" | "processing" | "financial-review" | "report-type" | "intake" | "interview" | "status";

type UploadResult = {
  company_id: number;
  document_id: number;
  document_ids?: number[];
  reused_document_ids?: number[];
  filenames?: string[];
  status: string;
  demo_mode: boolean;
};

type AdditionalUploadContext = {
  title: string;
  detail: string;
  items: string[];
};

type AnnualPnlConfirmationPeriod = { period: string; label: string };

type GenerateResult = {
  report_id: number;
  status: string;
  checkout_url?: string | null;
};

type WizardDocumentStatus = {
  id: number;
  filename?: string;
  extraction_status: "pending" | "processing" | "done" | "failed" | string;
  message: string;
  demo_mode: boolean;
};

type FinancialReviewSource = {
  document_id: number;
  filename: string;
  value: number;
  currency: string | null;
  confidence: number | null;
  source_page?: number;
};

type FinancialReviewConflict = {
  id: string;
  statement: string;
  row_key: string;
  row_label: string;
  period: string;
  suggested_document_id: number;
  selected_document_id: number;
  resolved: boolean;
  sources: FinancialReviewSource[];
};

type FinancialSourceLineConflict = {
  id: string;
  document_id: number;
  filename: string;
  statement: string;
  row_key: string;
  row_label: string;
  period: string;
  source_lines: Array<{
    raw_label: string;
    value: number;
    currency: string | null;
    confidence: number | null;
    source_page?: number;
  }>;
};

type BalanceSheetReview = {
  ready: boolean;
  warnings: string[];
  issues: string[];
  periods: Array<{
    period: string;
    classifications: Array<{ key: string; label: string; value: number; source_filename: string }>;
    missing_categories: string[];
    unclassified_lines: string[];
    checks: Array<{ name: string; status: string; difference: number }>;
  }>;
};

type CashFlowReview = {
  ready: boolean;
  warnings: string[];
  issues: string[];
  periods: Array<{
    period: string;
    classifications: Array<{ key: string; label: string; value: number; source_filename: string }>;
    missing_categories: string[];
    checks: Array<{ name: string; status: string; difference: number }>;
    operating_cash_conversion: number | null;
    operating_cash_conversion_status?: string;
  }>;
};

type IncomeStatementReview = {
  ready: boolean;
  warnings: string[];
  issues: string[];
  alias_conflicts?: Array<{
    period: string;
    period_label?: string;
    group: string;
    label: string;
    reasons: string[];
    source_rows: Array<{
      row_key: string;
      row_label: string;
      raw_label: string;
      source_filename: string;
      value: number;
      currency: string | null;
      source_page?: number;
    }>;
  }>;
  periods: Array<{
    period: string;
    period_label?: string;
    checks: Array<{
      name: string;
      status: string;
      difference: number;
      tolerance?: number;
      input_keys: string[];
    }>;
  }>;
};

type ReportingCurrencyReview = {
  ready: boolean;
  currency: string | null;
  currencies: string[];
  unidentified_sources?: Array<{ document_id: number; filename: string }>;
  user_confirmed_sources?: Array<{ document_id: number; filename: string }>;
  issues: string[];
  message: string;
};

type ReportingUnitReview = {
  ready: boolean;
  unidentified_sources: Array<{ document_id: number; filename: string }>;
  conflicting_sources: Array<{ document_id: number; filename: string }>;
  issue: string | null;
  message: string;
};

type DocumentIdentityReview = {
  document_id: number;
  filename: string;
  business_name: string;
  detected_entity_name: string | null;
  source_page: number | null;
  status: "matched" | "needs_confirmation" | "confirmed" | "not_detected";
  relationship: string | null;
};

type DocumentIdentityRelationship =
  | "same_business_other_name";

type FinancialReview = {
  rows?: FinancialRow[];
  financial_ratio_table?: { headers: string[]; rows: string[][] };
  financial_analysis_model?: {
    periods: string[];
    period_labels?: Record<string, string>;
    warnings?: string[];
    metrics: Array<{
      key: string;
      label: string;
      kind: "amount" | "multiple";
      values: Record<string, number | null>;
      statuses: Record<string, string>;
      currencies: Record<string, string | null>;
    }>;
  };
  status: "ready" | "needs_review";
  generation_mode?: "demo" | "provider" | "evidence";
  document_ids: number[];
  conflicts: FinancialReviewConflict[];
  unresolved_conflict_ids: string[];
  unresolved_source_line_conflicts?: FinancialSourceLineConflict[];
  invalid_override_ids: string[];
  warnings: string[];
  currency_review?: ReportingCurrencyReview;
  unit_review?: ReportingUnitReview;
  numeric_review?: { ready: boolean; message: string; sources: Array<{
    document_id: number | null; filename: string; statement: string; row_key: string; period: string; source_page?: number;
  }> };
  balance_sheet: BalanceSheetReview;
  cash_flow: CashFlowReview;
  income_statement?: IncomeStatementReview;
  document_identity_review?: DocumentIdentityReview[];
  excel_formula_issues?: Array<{
    document_id: number;
    filename: string;
    count: number | null;
    cells: Array<{ sheet: string; cell: string; reason: string }>;
    scan_failed?: boolean;
    legacy_format?: boolean;
  }>;
  readiness?: Partial<Record<WizardReportType, ReportReadiness>>;
};

function hasStatementArithmeticIssues(review: FinancialReview) {
  return Boolean(review.income_statement?.issues.length || review.balance_sheet.issues.length || review.cash_flow.issues.length);
}

function hasUnresolvedFinancialReview(review: FinancialReview | null) {
  return Boolean(
    review && (
      review.unresolved_conflict_ids.length > 0
      || review.invalid_override_ids.length > 0
      || (review.unresolved_source_line_conflicts?.length ?? 0) > 0
      || (review.excel_formula_issues?.length ?? 0) > 0
      || hasStatementArithmeticIssues(review)
    ),
  );
}

function hasUnconfirmedDocumentIdentity(review: FinancialReview | null) {
  return Boolean(review?.document_identity_review?.some((item) => item.status === "needs_confirmation"));
}

function needsSourceConfirmation(review: FinancialReview | null) {
  return Boolean(review && (
    review.unit_review?.ready === false || review.numeric_review?.ready === false || hasUnconfirmedDocumentIdentity(review)
  ));
}

type WizardProps = {
  user: CurrentUser;
  pilotMode?: boolean;
  testCheckout?: boolean;
  checkoutOpen?: boolean;
  localUsabilitySandbox?: boolean;
};

type SavedWizardDraft = {
  version: 1;
  draft_revision?: number;
  step: WizardStep;
  business_name: string;
  company_id: number | null;
  document_ids: number[];
  report_type: WizardReportType | null;
  report_id: number | null;
  intake_drafts: Partial<Record<WizardReportType, IntakeDraft>>;
  overrides: Record<string, number>;
  confirmed_annual_pnl_periods?: AnnualPnlConfirmationPeriod[];
  financial_scenario?: FinancialScenarioDraft | null;
};

function wizardDraftKey(draft: Pick<SavedWizardDraft, "company_id" | "business_name">) {
  if (draft.company_id) return `company:${draft.company_id}`;
  const name = wizardBusinessNameKey(draft.business_name);
  return name ? `name:${name}` : "default";
}

function wizardBusinessNameKey(name: string) {
  return name.trim().toLocaleLowerCase("en-NZ").replace(/\s+/g, " ");
}

// File metadata can match for different statement contents. Give each selected
// File its own UI identity; the server checks content hashes when uploading.
const financialFileIds = new WeakMap<File, number>();
let nextFinancialFileId = 0;
function financialFileKey(file: File) {
  let id = financialFileIds.get(file);
  if (id === undefined) {
    id = ++nextFinancialFileId;
    financialFileIds.set(file, id);
  }
  return id;
}

function mergeFinancialFiles(existingFiles: File[], nextFiles: File[]) {
  const merged = [...existingFiles];
  const seen = new Set(existingFiles.map(financialFileKey));
  for (const file of nextFiles) {
    const key = financialFileKey(file);
    if (seen.has(key)) continue;
    merged.push(file);
    seen.add(key);
  }
  return merged;
}

function formatFinancialReviewValue(value: number, currency: string | null) {
  const formatted = new Intl.NumberFormat("en-NZ", {
    maximumFractionDigits: 0,
  }).format(value);
  const prefix = currency === "NZD" ? "$" : currency ? `${currency} ` : "";
  return `${prefix}${formatted}`;
}

export function Wizard({ user, pilotMode = false, testCheckout = false, checkoutOpen = false, localUsabilitySandbox = false }: WizardProps) {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [step, setStep] = useState<WizardStep>("upload");
  const [businessName, setBusinessName] = useState("");
  const [selectedCompanyId, setSelectedCompanyId] = useState<number | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [draggingFile, setDraggingFile] = useState(false);
  const [upload, setUpload] = useState<UploadResult | null>(null);
  const [uploadNotice, setUploadNotice] = useState("");
  const interviewDocumentIds = useMemo(() => upload?.document_ids?.length ? upload.document_ids : upload ? [upload.document_id] : [], [upload]);
  const [documentStatus, setDocumentStatus] = useState<WizardDocumentStatus | null>(null);
  const [batchDocumentStatuses, setBatchDocumentStatuses] = useState<WizardDocumentStatus[]>([]);
  const [financialReview, setFinancialReview] = useState<FinancialReview | null>(null);
  const [sourceRefreshRequired, setSourceRefreshRequired] = useState(false);
  const [financialReconciliationOverrides, setFinancialReconciliationOverrides] = useState<Record<string, number>>({});
  const [confirmedAnnualPnlPeriods, setConfirmedAnnualPnlPeriods] = useState<AnnualPnlConfirmationPeriod[]>([]);
  const [identityRelationships, setIdentityRelationships] = useState<Record<number, DocumentIdentityRelationship | "">>({});
  const [financialScenarioDraft, setFinancialScenarioDraft] = useState<FinancialScenarioDraft | null>(null);
  const [scenarioOpenRequest, setScenarioOpenRequest] = useState(0);
  const [savingAnnualPnlConfirmation, setSavingAnnualPnlConfirmation] = useState(false);
  const [additionalUploadContext, setAdditionalUploadContext] = useState<AdditionalUploadContext | null>(null);
  const [reportType, setReportType] = useState<WizardReportType | null>(null);
  const [intakeDrafts, setIntakeDrafts] = useState<Partial<Record<WizardReportType, IntakeDraft>>>({});
  const [reportId, setReportId] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [draftLoaded, setDraftLoaded] = useState(false);
  const [saveMessage, setSaveMessage] = useState("Loading your saved application…");
  const saveQueue = useRef<Promise<unknown>>(Promise.resolve());
  const draftRevisions = useRef<Record<string, number>>({});
  const uncertainWrite = useRef<{ source: string; key: string; payload: string } | null>(null);
  const conflictRef = useRef(false);
  const initialDraftReady = useRef(false);
  const restoredDraftPresent = useRef(false);
  const [draftConflict, setDraftConflict] = useState(false);
  const saveRevision = useRef(0);
  const hasUnsavedChanges = useRef(false);
  const pendingDraftBody = useRef<string | null>(null);
  const navigationPending = useRef(false);
  const saveTimer = useRef<number | undefined>(undefined);
  const [saveAttempt, setSaveAttempt] = useState(0);
  const wizardMain = useRef<HTMLElement>(null);
  const previousStep = useRef<WizardStep>(step);

  async function persistDraft(body: string) {
    if (conflictRef.current) throw new ApiError(409, "This application was saved in another session.");
    async function sendUncertainWrite() {
      const pending = uncertainWrite.current;
      if (!pending) return;
      const controller = new AbortController();
      const deadline = window.setTimeout(() => controller.abort(), 15_000);
      try {
        const result = await apiFetch<{ draft_revision: number }>("/wizard/draft", {
          method: "PUT", headers: { "Content-Type": "application/json" }, body: pending.payload,
          signal: controller.signal,
        });
        draftRevisions.current[pending.key] = result.draft_revision;
        uncertainWrite.current = null;
      } catch (error) {
        // A connection or server error can occur after the write committed.
        // Retain the exact request for an idempotent retry before newer edits.
        if (error instanceof ApiError && error.status < 500) uncertainWrite.current = null;
        throw error;
      } finally {
        window.clearTimeout(deadline);
      }
    }
    try {
      if (uncertainWrite.current) {
        const previousBody = uncertainWrite.current.source;
        await sendUncertainWrite();
        if (previousBody === body) return;
      }
      const draft = JSON.parse(body) as SavedWizardDraft;
      const key = wizardDraftKey(draft);
      const nameKey = wizardDraftKey({ company_id: null, business_name: draft.business_name });
      uncertainWrite.current = { source: body, key, payload: JSON.stringify({
        ...draft, write_id: crypto.randomUUID(), expected_revision: draftRevisions.current[key] ?? 0,
        previous_name_revision: draft.company_id ? draftRevisions.current[nameKey] ?? null : null,
      }) };
      await sendUncertainWrite();
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        conflictRef.current = true;
        setDraftConflict(true);
        setSaveMessage("A newer saved version exists in another session. Your edits are still on this page.");
      }
      throw error;
    }
  }

  useEffect(() => {
    if (!draftLoaded) {
      previousStep.current = step;
      return;
    }
    if (previousStep.current === step) return;
    previousStep.current = step;
    const frame = window.requestAnimationFrame(() => {
      const heading = wizardMain.current?.querySelector<HTMLElement>("h1")
        ?? wizardMain.current?.querySelector<HTMLElement>("h2");
      if (heading) {
        heading.tabIndex = -1;
        heading.focus({ preventScroll: true });
      }
    });
    return () => window.cancelAnimationFrame(frame);
  }, [step, draftLoaded]);

  useEffect(() => () => {
    // Client-side history navigation can unmount the wizard before the debounce
    // fires. Queue the latest draft after earlier writes so it remains the last save.
    const body = pendingDraftBody.current;
    if (body === null) return;
    pendingDraftBody.current = null;
    saveQueue.current = saveQueue.current.catch(() => undefined).then(() => persistDraft(body)).catch(() => undefined);
  }, []);

  useEffect(() => {
    function warnBeforeUnload(event: BeforeUnloadEvent) {
      if (!hasUnsavedChanges.current) return;
      event.preventDefault();
      event.returnValue = "";
    }
    window.addEventListener("beforeunload", warnBeforeUnload);
    return () => window.removeEventListener("beforeunload", warnBeforeUnload);
  }, []);

  function confirmLeaving() {
    return !hasUnsavedChanges.current || window.confirm(
      "Your latest changes have not been saved. Leave this page now?",
    );
  }

  async function saveBeforeLogout() {
    const body = pendingDraftBody.current;
    if (body === null) return true;
    window.clearTimeout(saveTimer.current);
    const revision = ++saveRevision.current;
    const write = saveQueue.current.catch(() => undefined).then(() => persistDraft(body));
    saveQueue.current = write;
    try {
      await write;
      if (revision === saveRevision.current) {
        pendingDraftBody.current = null;
        hasUnsavedChanges.current = false;
      }
      return !hasUnsavedChanges.current || confirmLeaving();
    } catch {
      if (!conflictRef.current) setSaveMessage("Your latest changes could not be saved. Keep this page open and try again.");
      return confirmLeaving();
    }
  }

  function navigateWithDraft(event: { preventDefault: () => void }, href: string) {
    if (!hasUnsavedChanges.current) return;
    event.preventDefault();
    if (navigationPending.current) return;
    navigationPending.current = true;
    setSaveMessage("Saving your application before leaving…");
    void saveBeforeLogout().then((canLeave) => {
      if (canLeave) router.push(href);
    }).finally(() => {
      navigationPending.current = false;
    });
  }

  useEffect(() => {
    let cancelled = false;
    async function restoreDraft() {
      try {
        const search = new URLSearchParams(window.location.search);
        const paymentReturn = search.get("payment");
        const paymentReportId = Number(search.get("report_id"));
        const requestedCompanyId = search.get("company_id");
        const requestedBusinessName = search.get("business_name");
        const startNewApplication = search.get("new_application") === "true";
        const addStatements = search.get("add_statements") === "true";
        const reviewFigures = search.get("review_figures") === "true";
        const draftUrl = new URLSearchParams();
        if (requestedCompanyId) {
          const companyId = Number(requestedCompanyId);
          if (!Number.isSafeInteger(companyId) || companyId <= 0) {
            throw new Error("That business selection is not valid.");
          }
          draftUrl.set("company_id", String(companyId));
        } else if (requestedBusinessName) {
          draftUrl.set("business_name", requestedBusinessName);
        } else if (startNewApplication) {
          draftUrl.set("new_application", "true");
        }
        const query = draftUrl.toString();
        const draft = await apiFetch<SavedWizardDraft | null>(`/wizard/draft${query ? `?${query}` : ""}`);
        if (cancelled) return;
        restoredDraftPresent.current = Boolean(draft);
        if (draft?.draft_revision !== undefined) draftRevisions.current[wizardDraftKey(draft)] = draft.draft_revision;
        if (requestedCompanyId) {
          const companyId = Number(requestedCompanyId);
          if (addStatements) {
            const saved = await apiFetch<{ company_id: number; business_name: string; demo_mode: boolean; documents: Array<{ id: number; filename: string; extraction_status: string }> }>(`/wizard/company/${companyId}/documents`);
            if (cancelled) return;
            setSelectedCompanyId(saved.company_id);
            setBusinessName(saved.business_name);
            if (draft?.company_id === companyId && draft.step !== "status") {
              setReportType(draft.report_type);
              setIntakeDrafts(draft.intake_drafts);
            }
            const ready = saved.documents.filter((document) => document.extraction_status === "done");
            if (ready.length) {
              setUpload({ company_id: saved.company_id, document_id: ready[0].id,
                document_ids: ready.map((document) => document.id), filenames: ready.map((document) => document.filename),
                status: "done", demo_mode: saved.demo_mode });
            }
            setDraftLoaded(true);
            setSaveMessage("Adding statements to the selected business. Previously completed statements will remain available.");
            return;
          }
          if (draft && draft.company_id === companyId && draft.step !== "status") {
            window.history.replaceState(null, "", window.location.pathname);
          } else {
            setFinancialScenarioDraft(null);
            const saved = await apiFetch<{ company_id: number; business_name: string; demo_mode: boolean; documents: Array<{ id: number; filename: string; extraction_status: string }> }>(`/wizard/company/${companyId}/documents`);
            if (cancelled) return;
            const readyDocuments = saved.documents.filter((document) => document.extraction_status === "done");
            setBusinessName(saved.business_name);
            setSelectedCompanyId(saved.company_id);
            if (!readyDocuments.length) {
              setError("There are no completed statements for this business yet. Wait for an upload to finish or add a completed statement.");
              setDraftLoaded(true);
              window.history.replaceState(null, "", window.location.pathname);
              return;
            }
            const documentIds = readyDocuments.map((document) => document.id);
            setUpload({ company_id: saved.company_id, document_id: documentIds[0], document_ids: documentIds,
              filenames: readyDocuments.map((document) => document.filename), status: "done", demo_mode: saved.demo_mode });
            setDocumentStatus({ id: documentIds[0], extraction_status: "done",
              message: `Using ${readyDocuments.length} completed statement${readyDocuments.length === 1 ? "" : "s"} saved for ${saved.business_name}.`,
              demo_mode: saved.demo_mode });
            setStep("processing");
            setDraftLoaded(true);
            setSaveMessage("Saved statements loaded. Your report answers will be saved to your account.");
            window.history.replaceState(null, "", window.location.pathname);
            return;
          }
        }
        if (requestedBusinessName) {
          const requestedName = wizardBusinessNameKey(requestedBusinessName);
          const savedName = draft ? wizardBusinessNameKey(draft.business_name) : null;
          if (!draft || draft.step === "status" || savedName !== requestedName) {
            setFinancialScenarioDraft(null);
            setBusinessName(requestedBusinessName.slice(0, 200));
            setDraftLoaded(true);
            setSaveMessage("Add or update statements for this business. Your answers will be saved to your account.");
            window.history.replaceState(null, "", window.location.pathname);
            return;
          }
        }
        if (startNewApplication) {
          window.history.replaceState(null, "", window.location.pathname);
        }
        if (draft) {
          let restoredReview: FinancialReview | null = null;
          let restoredUpload: UploadResult | null = null;
          let restoredNeedsProcessing = false;
          if (draft.company_id && draft.document_ids.length) {
            const statuses = await Promise.all(draft.document_ids.map((id) =>
              apiFetch<WizardDocumentStatus>(`/wizard/document/${id}/status`)));
            const status = statuses.find((item) => item.extraction_status !== "done") ?? statuses[0];
            restoredNeedsProcessing = draft.step !== "status" && statuses.some((item) => item.extraction_status !== "done");
            restoredUpload = { company_id: draft.company_id, document_id: draft.document_ids.at(-1)!, document_ids: draft.document_ids, status: status.extraction_status, demo_mode: status.demo_mode };
            if (!restoredNeedsProcessing && status.extraction_status === "done" && (reviewFigures || !["processing", "upload", "status"].includes(draft.step))) {
              restoredReview = await postJson<FinancialReview>("/wizard/financial-review", {
                company_id: draft.company_id, source_document_ids: draft.document_ids,
                financial_reconciliation_overrides: draft.overrides,
                confirmed_annual_pnl_periods: draft.confirmed_annual_pnl_periods ?? [],
              });
            }
          }
          if (cancelled) return;
          setBusinessName(draft.business_name);
          if (draft.step === "upload") setSelectedCompanyId(draft.company_id);
          setUpload(restoredUpload);
          setFinancialReview(restoredReview);
          setFinancialReconciliationOverrides(draft.overrides);
          setConfirmedAnnualPnlPeriods(draft.confirmed_annual_pnl_periods ?? []);
          setFinancialScenarioDraft(draft.financial_scenario ?? null);
          setIntakeDrafts(draft.intake_drafts);
          setReportType(draft.report_type);
          setReportId(draft.report_id);
          setStep(restoredNeedsProcessing ? "processing" : restoredReview && hasUnresolvedFinancialReview(restoredReview)
            ? "financial-review"
            : restoredReview && reviewFigures
              ? "report-type"
            : restoredReview && draft.step !== "status" && needsSourceConfirmation(restoredReview)
              ? "report-type"
              : draft.step);
        }
        if ((paymentReturn === "success" || paymentReturn === "cancelled") && Number.isSafeInteger(paymentReportId) && paymentReportId > 0) {
          setReportId(paymentReportId);
          setStep("status");
          if (paymentReturn === "cancelled") setError("Checkout was cancelled. You can reopen secure checkout below when you are ready.");
          window.history.replaceState(null, "", window.location.pathname);
        }
        setDraftLoaded(true);
        setSaveMessage(draft?.company_id ? "Saved application restored." : "Your answers will be saved to your account. Files are saved when you continue.");
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiError && err.status === 401) {
            router.replace("/login");
            return;
          }
          setSaveMessage(err instanceof Error ? `Could not restore your application: ${err.message}. Reload to try again.` : "Could not restore your application. Reload to try again.");
          // Do not enable autosave with empty state after a failed restore.
          // The existing draft must remain intact until it can be loaded.
        }
      }
    }
    void restoreDraft();
    return () => { cancelled = true; };
  }, [router]);

  useEffect(() => {
    if (!draftLoaded) return;
    // Opening a saved application must not invalidate another session's revision.
    if (!initialDraftReady.current) {
      initialDraftReady.current = true;
      if (restoredDraftPresent.current) return;
    }
    hasUnsavedChanges.current = true;
    const revision = ++saveRevision.current;
    const savingTimer = window.setTimeout(() => setSaveMessage("Saving your application…"), 0);
    const draft: SavedWizardDraft = {
        version: 1, step, business_name: businessName, company_id: selectedCompanyId ?? upload?.company_id ?? null,
        document_ids: upload?.document_ids ?? (upload ? [upload.document_id] : []),
        report_type: reportType, report_id: reportId, intake_drafts: intakeDrafts,
        overrides: financialReconciliationOverrides,
        confirmed_annual_pnl_periods: confirmedAnnualPnlPeriods,
        financial_scenario: financialScenarioDraft,
    };
    const body = JSON.stringify(draft);
    pendingDraftBody.current = body;
    const timer = window.setTimeout(() => {
      // Serialize writes so slower requests cannot overwrite newer answers.
      saveQueue.current = saveQueue.current.catch(() => undefined).then(() => persistDraft(body)).then(() => {
        if (revision === saveRevision.current) {
          hasUnsavedChanges.current = false;
          pendingDraftBody.current = null;
          setSaveMessage(upload ? "Saved to your account. You can return to this application." : "Answers saved. Select your files again if you leave before uploading.");
        }
      })
        .catch(() => { if (revision === saveRevision.current && !conflictRef.current) setSaveMessage("Your latest changes could not be saved. Keep this page open and try again."); });
    }, 500);
    saveTimer.current = timer;
    return () => { window.clearTimeout(timer); window.clearTimeout(savingTimer); };
  }, [draftLoaded, step, businessName, selectedCompanyId, upload, reportType, reportId, intakeDrafts, financialReconciliationOverrides, confirmedAnnualPnlPeriods, financialScenarioDraft, saveAttempt]);

  useEffect(() => {
    if (step !== "processing" || !upload) return;
    let cancelled = false;
    let timer: number | undefined;
    let terminal = false;

    async function readStatus(documentId: number): Promise<WizardDocumentStatus> {
      const controller = new AbortController();
      let deadline: number | undefined;
      try {
        return await Promise.race([
          apiFetch<WizardDocumentStatus>(`/wizard/document/${documentId}/status`, {
            signal: controller.signal,
          }),
          new Promise<never>((_, reject) => {
            deadline = window.setTimeout(() => {
              reject(new Error("The status check timed out. AccountIQ will retry shortly."));
              controller.abort();
            }, 20_000);
          }),
        ]);
      } finally {
        if (deadline !== undefined) window.clearTimeout(deadline);
      }
    }

    async function loadDocumentStatus() {
      try {
        const documentIds = upload!.document_ids?.length
          ? upload!.document_ids
          : [upload!.document_id];
        const statuses = await Promise.all(
          documentIds.map(readStatus),
        );
        if (cancelled) return;
        setBatchDocumentStatuses(statuses.map((status, index) => ({ ...status, id: documentIds[index] })));
        const failedStatus = statuses.find((status) => status.extraction_status === "failed");
        const waitingStatus = statuses.find((status) => !["done", "failed"].includes(status.extraction_status));
        const doneCount = statuses.filter((status) => status.extraction_status === "done").length;
        const aggregateStatus = waitingStatus ?? failedStatus ?? statuses[statuses.length - 1];
        setDocumentStatus({
          ...aggregateStatus,
          message:
            statuses.length > 1
              ? `${doneCount} of ${statuses.length} financial files ready. ${
                  failedStatus?.message ??
                  waitingStatus?.message ??
                  "All financial statements are ready."
                }`
              : aggregateStatus.message,
        });
        // A successful retry means the earlier polling error has recovered.
        // Clear it while extraction continues so a transient connection issue
        // does not remain displayed as an active failure.
        setError("");
        if (statuses.every((status) => status.extraction_status === "done")) {
          const financialReviewResult = await postJson<FinancialReview>("/wizard/financial-review", {
            company_id: upload!.company_id,
            source_document_ids: documentIds,
            confirmed_annual_pnl_periods: confirmedAnnualPnlPeriods,
          });
          if (cancelled) return;
          const suggestedOverrides = Object.fromEntries(
            financialReviewResult.conflicts.map((conflict) => [
              conflict.id,
              conflict.suggested_document_id,
            ]),
          );
          setFinancialReview(financialReviewResult);
          setFinancialReconciliationOverrides(suggestedOverrides);
          setError("");
          setReportType((current) => current ?? SELF_SERVE_REPORT_TYPE);
          terminal = true;
          setStep(
            hasUnresolvedFinancialReview(financialReviewResult)
              ? "financial-review"
              : "report-type",
          );
        } else if (failedStatus && !waitingStatus) {
          terminal = true;
          setError(failedStatus.message);
        }
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          terminal = true;
          router.replace("/login");
          return;
        }
        setError(err instanceof Error ? err.message : "We could not check the uploaded file.");
      } finally {
        // Wait for the previous request and review to finish before polling
        // again. Overlapping requests can restore an older error or status.
        if (!cancelled && !terminal) timer = window.setTimeout(loadDocumentStatus, 2000);
      }
    }

    loadDocumentStatus();
    return () => {
      cancelled = true;
      if (timer !== undefined) window.clearTimeout(timer);
    };
  }, [router, step, upload, confirmedAnnualPnlPeriods]);

  function handleAuthError(err: unknown) {
    if (err instanceof ApiError && err.status === 401) {
      router.replace("/login");
      return true;
    }
    return false;
  }

  function handleFiles(nextFiles: File[], { append = false }: { append?: boolean } = {}) {
    let selectedFiles = append ? [...files] : [];
    const rejected: string[] = [];
    for (const file of nextFiles) {
      const candidate = mergeFinancialFiles(selectedFiles, [file]);
      const validationError = validateFinancialFiles(candidate);
      if (validationError) {
        rejected.push(`${file.name} was not added. ${validationError}`);
      } else {
        selectedFiles = candidate;
      }
    }
    setError(rejected.join(" "));
    setFiles(selectedFiles);
  }

  function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    handleFiles(Array.from(event.target.files ?? []), { append: files.length > 0 });
    event.currentTarget.value = "";
  }

  function dropFile(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDraggingFile(false);
    handleFiles(Array.from(event.dataTransfer.files ?? []), { append: files.length > 0 });
  }

  function removeSelectedFile(fileToRemove: File) {
    setError("");
    setFiles((currentFiles) => currentFiles.filter((file) => file !== fileToRemove));
  }

  async function submitUpload() {
    setError("");
    const name = businessName.trim();
    if (!name) {
      setError("Business name is required.");
      return;
    }
    if (files.length === 0) {
      setError("Please select at least one financial statement file.");
      return;
    }

    const body = new FormData();
    body.append("business_name", name);
    const targetCompanyId = selectedCompanyId ?? upload?.company_id;
    if (targetCompanyId) body.append("company_id", String(targetCompanyId));
    files.forEach((selectedFile) => {
      body.append("files", selectedFile);
    });

    const previousUpload = upload;
    const previousDocumentIds = previousUpload?.document_ids?.length
      ? previousUpload.document_ids
      : previousUpload?.document_id
        ? [previousUpload.document_id]
        : [];

    setLoading(true);
    try {
      const result = await postForm<UploadResult>("/wizard/upload", body);
      const newDocumentIds = result.document_ids?.length
        ? result.document_ids
        : [result.document_id];
      const reusedIds = new Set(result.reused_document_ids ?? []);
      const reusedNames = newDocumentIds.flatMap((documentId, index) =>
        reusedIds.has(documentId) ? [result.filenames?.[index] ?? "a selected statement"] : [],
      );
      const newFileCount = newDocumentIds.filter((documentId) => !reusedIds.has(documentId)).length;
      const reuseNotice = reusedNames.length === 1
        ? `${reusedNames[0]} is already saved for this business. AccountIQ reused its statement record.`
        : reusedNames.length > 1
          ? `These statements are already saved for this business: ${reusedNames.join(", ")}. AccountIQ reused their statement records.`
          : "";
      setUploadNotice(reuseNotice && newFileCount
        ? `${reuseNotice} AccountIQ is reading ${newFileCount} new statement${newFileCount === 1 ? "" : "s"}.`
        : reuseNotice);
      const documentIds = previousUpload?.company_id === result.company_id
        ? Array.from(new Set([...previousDocumentIds, ...newDocumentIds]))
        : newDocumentIds;
      if (previousUpload?.company_id !== result.company_id) setConfirmedAnnualPnlPeriods([]);
      setSelectedCompanyId(result.company_id);
      if (new URLSearchParams(window.location.search).has("add_statements")) {
        window.history.replaceState(null, "", window.location.pathname);
      }
      setUpload({
        ...result,
        document_id: documentIds[documentIds.length - 1],
        document_ids: documentIds,
      });
      setDocumentStatus({
        id: result.document_id,
        extraction_status: result.status,
        message: result.demo_mode
          ? "Demo mode is reading your uploaded financials and using simulated public research and report assumptions for this test journey."
          : "We are reading the financial statements and checking the extracted figures.",
        demo_mode: result.demo_mode,
      });
      setStep("processing");
    } catch (err) {
      if (!handleAuthError(err)) {
        setError(err instanceof Error ? err.message : "Upload failed. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }

  function reviewAdditionalAnswers(answers: Record<string, unknown>) {
    if (!reportType) return;
    setIntakeDrafts((current) => ({ ...current, [reportType]: { ...current[reportType], preparedAnswers: answers } }));
    setStep("interview");
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  async function generateReport(answers: Record<string, unknown>) {
    if (!upload || !reportType) {
      setError("Missing upload or report type.");
      return;
    }

    setLoading(true);
    setError("");
    try {
      const endpoint = reportType === "valuation_advisory" && !user.is_admin
        ? "/wizard/report/checkout"
        : "/wizard/report/generate";
      const result = await postJson<GenerateResult>(endpoint, {
        company_id: upload.company_id,
        source_document_id: upload.document_id,
        source_document_ids: upload.document_ids?.length ? upload.document_ids : [upload.document_id],
        financial_reconciliation_overrides: financialReconciliationOverrides,
        confirmed_annual_pnl_periods: confirmedAnnualPnlPeriods,
        report_type: reportType,
        intake_answers: answers,
        ...(financialScenarioDraft?.include_in_report
          && financialScenarioDraft.result
          && financialScenarioDraft.calculation_payload
          ? {
              financial_scenario: {
                include_in_report: true,
                calculation_payload: {
                  ...financialScenarioDraft.calculation_payload,
                  ...(financialScenarioDraft.include_reverse_stress ? { include_reverse_stress: true } : {}),
                  ...(reportType === "bank_credit_paper" && financialScenarioDraft.credit_scope
                    ? { credit_scope: financialScenarioDraft.credit_scope } : {}),
                },
              },
            }
          : {}),
      });
      setReportId(result.report_id);
      setStep("status");
      if (result.checkout_url) window.location.assign(result.checkout_url);
    } catch (err) {
      if (!handleAuthError(err)) {
        setError(err instanceof Error ? err.message : "Failed to queue report.");
      }
    } finally {
      setLoading(false);
    }
  }

  async function reuseAccounts(reviewDetails = false) {
    if (!upload) return;
    setLoading(true);
    setError("");
    try {
      const review = await postJson<FinancialReview>("/wizard/financial-review", {
        company_id: upload.company_id,
        source_document_ids: upload.document_ids?.length ? upload.document_ids : [upload.document_id],
        financial_reconciliation_overrides: financialReconciliationOverrides,
        confirmed_annual_pnl_periods: confirmedAnnualPnlPeriods,
      });
      setFinancialReview(review);
      setReportId(null);
      if (reviewDetails && reportType) {
        setIntakeDrafts((current) => ({
          ...current,
          [reportType]: { ...current[reportType], valuationStage: "questions", creditStage: "research-hints" },
        }));
      } else {
        // A new report should start with its questions even when the prior
        // report left the saved intake at the earnings or lending review.
        setIntakeDrafts((current) => Object.fromEntries(Object.entries(current).map(([key, draft]) => [
          key, { ...draft, valuationStage: "questions" as const, creditStage: "research-hints" as const },
        ])));
        setReportType(null);
      }
      setStep(
        hasUnresolvedFinancialReview(review)
          ? "financial-review"
          : needsSourceConfirmation(review)
            ? "report-type"
            : reviewDetails && reportType
              ? "intake"
              : "report-type",
      );
    } catch (err) {
      if (!handleAuthError(err)) setError(err instanceof Error ? err.message : "Could not reopen your accounts. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function confirmFinancialSources() {
    if (!upload) return;
    setLoading(true);
    setError("");
    try {
      const selections = { ...financialReconciliationOverrides };
      // The review card displays each suggested source as the selected option.
      // Treat clicking Continue as confirmation of those visible choices even
      // when a restored/reused review has not yet persisted them in state.
      for (const conflict of financialReview?.conflicts ?? []) {
        if (selections[conflict.id] === undefined) {
          selections[conflict.id] = conflict.suggested_document_id;
        }
      }
      let review: FinancialReview | null = null;
      for (let attempt = 0; attempt < 3; attempt += 1) {
        review = await postJson<FinancialReview>("/wizard/financial-review", {
          company_id: upload.company_id,
          source_document_ids: upload.document_ids?.length ? upload.document_ids : [upload.document_id],
          financial_reconciliation_overrides: selections,
          confirmed_annual_pnl_periods: confirmedAnnualPnlPeriods,
        });
        let removedInvalidSelection = false;
        for (const conflictId of review.invalid_override_ids) {
          if (Object.hasOwn(selections, conflictId)) {
            delete selections[conflictId];
            removedInvalidSelection = true;
          }
        }
        for (const conflict of review.conflicts) {
          if (selections[conflict.id] === undefined) {
            selections[conflict.id] = conflict.selected_document_id ?? conflict.suggested_document_id;
          }
        }
        if (!removedInvalidSelection || attempt === 2) break;
      }
      if (!review) return;
      setFinancialReview(review);
      setFinancialReconciliationOverrides(selections);
      if (hasUnresolvedFinancialReview(review)) {
        setError(review.excel_formula_issues?.length
          ? "Select a corrected workbook before continuing."
          : review.unresolved_source_line_conflicts?.length
          ? "The same file still contains conflicting extracted lines. Use the source-line review above to reclassify a duplicate, then recheck the figures."
          : review.unresolved_conflict_ids.length
            ? "These source choices revealed another figure difference. Review the added line, select its source, and continue."
            : hasStatementArithmeticIssues(review)
              ? "The selected statement totals still do not reconcile. Check the original pages and upload a clearer or corrected statement."
            : "One or more saved source choices are no longer available. Review the current figures and choose again.");
        setStep("financial-review");
        return;
      }
      setStep("report-type");
    } catch (err) {
      if (!handleAuthError(err)) setError(err instanceof Error ? err.message : "Could not recheck the selected figures.");
    } finally {
      setLoading(false);
    }
  }

  async function updateAnnualPnlConfirmation(
    period: AnnualPnlConfirmationPeriod,
    checked: boolean,
  ) {
    if (!upload || savingAnnualPnlConfirmation) return;
    const nextConfirmations = checked
      ? [...confirmedAnnualPnlPeriods.filter((item) => item.period !== period.period || item.label !== period.label), period]
      : confirmedAnnualPnlPeriods.filter((item) => item.period !== period.period || item.label !== period.label);
    setConfirmedAnnualPnlPeriods(nextConfirmations);
    setSavingAnnualPnlConfirmation(true);
    setError("");
    try {
      const review = await postJson<FinancialReview>("/wizard/financial-review", {
        company_id: upload.company_id,
        source_document_ids: upload.document_ids?.length ? upload.document_ids : [upload.document_id],
        financial_reconciliation_overrides: financialReconciliationOverrides,
        confirmed_annual_pnl_periods: nextConfirmations,
      });
      setFinancialReview(review);
    } catch (err) {
      setConfirmedAnnualPnlPeriods(confirmedAnnualPnlPeriods);
      if (!handleAuthError(err)) {
        setError(err instanceof Error ? err.message : "Could not save the P&L period confirmation.");
      }
    } finally {
      setSavingAnnualPnlConfirmation(false);
    }
  }

  async function confirmDocumentIdentity(review: DocumentIdentityReview) {
    if (!upload || loading || review.status !== "needs_confirmation" || !review.detected_entity_name) return;
    const relationship = identityRelationships[review.document_id];
    if (!relationship) return;
    setLoading(true);
    setError("");
    try {
      await postJson<DocumentIdentityReview>(`/wizard/document/${review.document_id}/identity-confirmation`, {
        company_id: upload.company_id,
        source_entity_name: review.detected_entity_name,
        relationship,
      });
      const updatedReview = await postJson<FinancialReview>("/wizard/financial-review", {
        company_id: upload.company_id,
        source_document_ids: upload.document_ids?.length ? upload.document_ids : [upload.document_id],
        financial_reconciliation_overrides: financialReconciliationOverrides,
        confirmed_annual_pnl_periods: confirmedAnnualPnlPeriods,
      });
      setFinancialReview(updatedReview);
      setIdentityRelationships((current) => {
        const next = { ...current };
        delete next[review.document_id];
        return next;
      });
    } catch (err) {
      if (!handleAuthError(err)) {
        setError(err instanceof Error ? err.message : "Could not confirm which business this statement belongs to.");
      }
    } finally {
      setLoading(false);
    }
  }

  function recoverFailedStatements(continueWithReady: boolean) {
    if (!upload) return;
    const ready = batchDocumentStatuses.filter((item) => item.extraction_status === "done");
    const failedCount = batchDocumentStatuses.filter((item) => item.extraction_status === "failed").length;
    if (continueWithReady && !ready.length) return;
    setSelectedCompanyId(upload.company_id);
    setUpload(ready.length ? {
      ...upload, document_id: ready[ready.length - 1].id, document_ids: ready.map((item) => item.id),
      filenames: ready.map((item) => item.filename ?? `Statement #${item.id}`), status: "done",
    } : null);
    setUploadNotice(`${failedCount} unreadable statement${failedCount === 1 ? " was" : "s were"} excluded. ${continueWithReady
      ? "Review whether the remaining statements cover the required periods."
      : "Add clearer copies to this business."}`);
    setDocumentStatus(null);
    setBatchDocumentStatuses([]);
    setFinancialReview(null);
    setFinancialReconciliationOverrides({});
    setConfirmedAnnualPnlPeriods([]);
    setFinancialScenarioDraft(null);
    setReportId(null);
    setError("");
    setFiles([]);
    if (fileInputRef.current) fileInputRef.current.value = "";
    setStep(continueWithReady ? "processing" : "upload");
  }

  function reset() {
    setSourceRefreshRequired(false);
    setStep("upload");
    setBusinessName("");
    setSelectedCompanyId(null);
    setFiles([]);
    setUploadNotice("");
    if (fileInputRef.current) fileInputRef.current.value = "";
    setUpload(null);
    setDocumentStatus(null);
    setBatchDocumentStatuses([]);
    setFinancialReview(null);
    setFinancialReconciliationOverrides({});
    setConfirmedAnnualPnlPeriods([]);
    setIdentityRelationships({});
    setFinancialScenarioDraft(null);
    setAdditionalUploadContext(null);
    setReportType(null);
    setIntakeDrafts({});
    setReportId(null);
    setError("");
  }

  function replaceFormulaWorkbook() {
    setSourceRefreshRequired(false);
    // Keep the business and answers, but exclude the faulty source from the
    // next upload. The corrected batch becomes the new source selection.
    setSelectedCompanyId(upload?.company_id ?? selectedCompanyId);
    setStep("upload");
    setFiles([]);
    setUploadNotice("");
    if (fileInputRef.current) fileInputRef.current.value = "";
    setUpload(null);
    setDocumentStatus(null);
    setFinancialReview(null);
    setFinancialReconciliationOverrides({});
    setConfirmedAnnualPnlPeriods([]);
    setFinancialScenarioDraft(null);
    setAdditionalUploadContext(null);
    setReportType(null);
    setReportId(null);
    setError("");
  }

  function startAdditionalUpload() {
    const readiness = reportType ? financialReview?.readiness?.[reportType] : undefined;
    const isCredit = reportType === "bank_credit_paper";
    setAdditionalUploadContext({
      title: readiness?.ready
        ? isCredit
          ? "Add lender evidence before preparing the paper"
          : "Add information to strengthen the valuation"
        : isCredit
          ? "Add the missing financial information for the credit paper"
          : "Add the missing financial information for the valuation",
      detail: readiness?.ready
        ? isCredit
          ? "The current upload can support an initial screening paper. These documents improve the lender view and help clear conditions before committee."
          : "The current upload can support the valuation. These documents improve trend analysis, maintainable earnings and the enterprise-to-equity bridge."
        : `The current upload is missing ${readiness ? describeReadinessIssues(readiness.issues) : "required financial information"}. AccountIQ will not fill those gaps with assumptions.`,
      items: (readiness?.follow_up_items ?? []).slice(0, 5).map((item) => item.label),
    });
    setStep("upload");
    setFiles([]);
    setUploadNotice("");
    if (fileInputRef.current) fileInputRef.current.value = "";
    setDocumentStatus(null);
    setFinancialReview(null);
    setFinancialReconciliationOverrides({});
    setReportId(null);
    setError("");
  }

  const selectedFileLabel =
    files.length === 0
      ? ""
      : files.length === 1
        ? "1 financial statement selected"
        : `${files.length} financial statements selected`;
  const selectedFileTotalBytes = files.reduce((total, file) => total + file.size, 0);
  const isFinancialReadinessError = /key valuation figures|valuation needs a reliable EBITDA basis|valuation cash-flow model needs revenue and EBITDA from the same financial period/i.test(error);
  const extractionFailed = step === "processing" && documentStatus?.extraction_status === "failed";
  const documentIdentityNeedsConfirmation = hasUnconfirmedDocumentIdentity(financialReview);
  const selectedReportReadiness = reportType && !needsSourceConfirmation(financialReview)
    ? financialReview?.readiness?.[reportType]
    : undefined;
  const selectedReadinessGuidance = readinessIssueGuidance(selectedReportReadiness?.issues ?? []);
  const analysisSourceLinksCurrent = !financialReview?.conflicts.some((conflict) =>
    (financialReconciliationOverrides[conflict.id] ?? conflict.suggested_document_id) !== conflict.selected_document_id);
  const scenarioSourceReady = Boolean(!sourceRefreshRequired && financialReview && analysisSourceLinksCurrent
    && !hasUnresolvedFinancialReview(financialReview) && !needsSourceConfirmation(financialReview));
  const workflowStep = step === "upload" || step === "processing" || step === "financial-review"
    ? 1
    : step === "status"
      ? 3
      : 2;
  const workflowSteps = [
    { number: 1, label: "Upload financials" },
    { number: 2, label: "Set report details" },
    { number: 3, label: "Review output" },
  ];

  return (
    <>
      <nav className="top-nav">
        <div className="nav-brand">
          <strong>AccountIQ</strong>
          <span>Step {step === "upload" || step === "processing" || step === "financial-review" ? "1" : step === "status" ? "3" : "2"} of 3</span>
        </div>
        <div className="nav-user">
          <Link href={user.is_admin ? "/admin/companies" : "/workspace"} onNavigate={(event) => navigateWithDraft(event, user.is_admin ? "/admin/companies" : "/workspace")}>{user.is_admin ? "Companies" : "Businesses & clients"}</Link>
          <Link href="/account" onNavigate={(event) => navigateWithDraft(event, "/account")}>My reports</Link>
          <Link href="/guide" target="_blank" rel="noreferrer">User guide (new tab)</Link>
          <span>{user.email}</span>
          <LogoutButton beforeLogout={saveBeforeLogout} />
        </div>
      </nav>

      <main className="wizard-shell" ref={wizardMain}>
        <p role="status">{saveMessage}</p>
        {draftConflict && <div className="alert alert-warning" role="alert">
          <p>Another session saved this application. Copy any edits you need before loading the saved version.</p>
          <button type="button" className="button button-secondary" onClick={() => {
            if (!window.confirm("Load the saved version? Unsaved edits on this page will be discarded.")) return;
            const query = new URLSearchParams();
            const companyId = selectedCompanyId ?? upload?.company_id;
            if (companyId) query.set("company_id", String(companyId));
            else if (businessName.trim()) query.set("business_name", businessName);
            hasUnsavedChanges.current = false;
            pendingDraftBody.current = null;
            window.location.assign(`/wizard${query.size ? `?${query}` : ""}`);
          }}>Load saved version</button>
        </div>}
        {saveMessage.startsWith("Your latest changes could not") ? <button className="button button-secondary" onClick={() => setSaveAttempt((value) => value + 1)}>Retry saving</button> : null}
        {!draftLoaded ? <p>Reload this page if your saved application does not appear.</p> : null}
        <div hidden={!draftLoaded}>
        <ol className="wizard-progress" aria-label="Report preparation progress">
          {workflowSteps.map(({ number, label }) => (
            <li
              key={number}
              className={number < workflowStep ? "complete" : number === workflowStep ? "current" : ""}
              aria-current={number === workflowStep ? "step" : undefined}
            >
              <span>{number}</span>
              <strong>{label}</strong>
            </li>
          ))}
        </ol>
        {error ? (
          <div role="alert" className="alert alert-error">
            <p>{error}</p>
            {isFinancialReadinessError ? (
              <div className="alert-actions">
                <p>
                  Upload a profit and loss statement with revenue and EBITDA for the same financial
                  period. If EBITDA is not reported, include matching-period profit, tax where
                  relevant, depreciation and finance-cost lines so AccountIQ can calculate it.
                </p>
                <button type="button" className="button button-secondary" onClick={reset}>
                  Upload clearer statements
                </button>
              </div>
            ) : null}
          </div>
        ) : null}

        {step === "upload" ? (
          <section className="wizard-card">
            <h1>Upload your financial statements</h1>
            {localUsabilitySandbox && <div className="alert alert-info" role="status">
              <strong>Local test workspace</strong>
              <p>Use fictional statements and business details only. This disposable test environment is not approved for confidential client records.</p>
            </div>}
            <div className="upload-guidance-panel" aria-label="Before uploading">
              <div>
                <span className="eyebrow">Before you upload</span>
                <p>Use only records you are authorised to handle. Leave out unrelated personal information and never include passwords or bank login details.</p>
              </div>
              <details>
                <summary>What happens after I continue?</summary>
                <ol>
                  <li>AccountIQ reads the statements and checks the periods and reporting units.</li>
                  <li>You review the extracted figures against the originals and resolve any gaps or conflicts.</li>
                  <li>Choose a report and answer questions about the business before preparing a draft.</li>
                </ol>
              </details>
            </div>
            {additionalUploadContext ? (
              <div className="upload-guidance-panel" aria-label="Why more files are requested">
                <div>
                  <span className="eyebrow">More information requested</span>
                  <h2>{additionalUploadContext.title}</h2>
                  <p>{additionalUploadContext.detail}</p>
                </div>
                {additionalUploadContext.items.length ? (
                  <ul>
                    {additionalUploadContext.items.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ) : null}
            <div className="upload-guidance-panel" aria-label="Best files for valuation and credit paper">
              <div>
                <span className="eyebrow">Best files for valuation or credit paper</span>
                <p>
                  Upload the statements you already have. AccountIQ reads the numbers first so
                  the report questions can stay short.
                </p>
              </div>
              <ul>
                <li>Profit and loss or income statement with revenue and profit/EBITDA</li>
                <li>Balance sheet with cash, borrowings and working-capital balances</li>
                <li>Upload multiple PDFs if the last 3-4 years are split across separate files</li>
              </ul>
            </div>
            <label htmlFor="business-name">
              Business name <span className="required" aria-hidden="true">*</span>
              <input
                id="business-name"
                value={businessName}
                readOnly={Boolean(selectedCompanyId || upload)}
                onChange={(event) => setBusinessName(event.target.value)}
                placeholder="e.g. Acme Holdings Ltd"
                autoComplete="organization"
              />
            </label>
            {selectedCompanyId && <p className="field-hint">Statements will be added to this selected business. Completed statements already saved for it will remain available.</p>}
            {uploadNotice && <p className="alert alert-info" role="status">{uploadNotice}</p>}
            <div className="wizard-upload-field">
              <span className="field-label">
                Financial statements <span className="required" aria-hidden="true">*</span>
              </span>
              <label
                className={draggingFile ? "drop-zone drag-over" : "drop-zone"}
                htmlFor="financial-file"
                onDragOver={(event) => {
                  event.preventDefault();
                  setDraggingFile(true);
                }}
                onDragLeave={() => setDraggingFile(false)}
                onDrop={dropFile}
              >
                <span className="drop-zone-icon" aria-hidden="true">
                  PDF
                </span>
                <strong>Click or drag financial files here</strong>
                <span>
                  PDF, Excel or Word. Up to 8 files, {formatFinancialUploadSize(MAX_FINANCIAL_FILE_BYTES)} each,
                  100 MB total per upload.
                </span>
                <span>Supported files are PDF, XLS, XLSX, XLSM and DOCX. File contents are checked before processing.</span>
                <input
                  ref={fileInputRef}
                  id="financial-file"
                  type="file"
                  multiple
                  accept={FINANCIAL_FILE_ACCEPT}
                  onChange={chooseFile}
                />
              </label>
              {files.length > 0 ? (
                <div className="selected-financial-files" aria-live="polite">
                  <div className="selected-financial-files-header">
                    <p className="wizard-note">
                      {selectedFileLabel} · {formatFinancialUploadSize(selectedFileTotalBytes)} total
                    </p>
                    <button
                      type="button"
                      className="button button-secondary button-small"
                      onClick={() => fileInputRef.current?.click()}
                    >
                      Add another file
                    </button>
                  </div>
                  {new Set(files.map((file) => file.name)).size < files.length ? <p className="wizard-note" role="status">
                    Some files share a name. Each selection is kept separately. AccountIQ checks file contents when uploading.
                  </p> : null}
                  <ul>
                    {files.map((selectedFile, index) => (
                      <li key={financialFileKey(selectedFile)}>
                        <span>
                          File {index + 1} · {selectedFile.name} ({(selectedFile.size / 1024 / 1024).toFixed(1)} MB)
                        </span>
                        <button type="button" aria-label={`Remove file ${index + 1}: ${selectedFile.name}`} onClick={() => removeSelectedFile(selectedFile)}>
                          Remove
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </div>
            <button className="button button-primary" onClick={submitUpload} disabled={loading}>
              {loading ? "Uploading..." : "Continue ->"}
            </button>
          </section>
        ) : null}

        {step === "processing" ? (
          <section className="wizard-card" aria-live="polite">
            <span className="eyebrow">Preparing your information</span>
            <h1>Reading your financial statements</h1>
            <p>
              {upload?.demo_mode
                ? "We are reading the uploaded financial statements and using simulated public research and report assumptions so you can test the journey without an API key."
                : "We are reading your financial history and balance sheet. Scanned accounts can take several minutes. You will check the figures before answering the business questions."}
            </p>
            <p className={`status-pill status-${documentStatus?.extraction_status ?? "processing"}`}>
              Status: {documentStatus?.extraction_status ?? "processing"}
            </p>
            <p className="wizard-note">
              {documentStatus?.message ?? "This usually takes a few moments."}
            </p>
            {extractionFailed ? (
              <div className="extraction-failure-help" aria-label="Upload guidance">
                  <strong>No report questions yet</strong>
                <p>
                  {batchDocumentStatuses.some((item) => item.extraction_status === "done")
                    ? "Some statements could not be read. You can continue with the completed statements or add clearer copies to this business."
                    : "We have not asked the report questions because the report needs usable financial history first. Upload a clearer file and AccountIQ will read it before asking for the private business or lending facts."}
                </p>
                <ul>
                  <li>Profit and loss or income statement showing revenue and profit/EBITDA</li>
                  <li>Balance sheet showing cash, borrowings and working-capital items</li>
                  <li>Ideally the last 3-4 financial years in one file or multiple PDFs</li>
                </ul>
                {batchDocumentStatuses.length > 1 && <ul aria-label="Statement reading results">
                  {batchDocumentStatuses.map((item) => <li key={item.id}>
                    {item.filename ?? `Statement #${item.id}`} · {item.extraction_status === "done" ? "Ready" : "Needs a clearer copy"}
                  </li>)}
                </ul>}
                {batchDocumentStatuses.some((item) => item.extraction_status === "done") && <button
                  className="button button-primary" type="button" onClick={() => recoverFailedStatements(true)}>
                  Continue with ready statements
                </button>}
                <button className="button button-secondary" type="button" onClick={() => recoverFailedStatements(false)}>
                  Upload clearer statements
                </button>
              </div>
            ) : null}
          </section>
        ) : null}

        {(step === "financial-review" || step === "report-type") && !sourceRefreshRequired && financialReview?.rows ? (
          <FinancialSnapshot rows={selectFinancialReviewSources(
            financialReview.rows, financialReview.conflicts, financialReconciliationOverrides,
          )} financialRatioTable={financialReview.financial_ratio_table}
          financialAnalysisModel={financialReview.financial_analysis_model}
          balanceSheetReview={financialReview.balance_sheet} cashFlowReview={financialReview.cash_flow}
          incomeStatementReview={financialReview.income_statement}
          analysisSourceLinksCurrent={analysisSourceLinksCurrent}
          scenarioSourceReady={scenarioSourceReady}
          financialScenarioDraft={financialScenarioDraft}
          onFinancialScenarioDraftChange={setFinancialScenarioDraft}
          scenarioOpenRequest={scenarioOpenRequest}
          scenarioReportType={reportType} />
        ) : null}

        {uploadNotice && (step === "financial-review" || step === "report-type") ? (
          <p className="alert alert-info" role="status">{uploadNotice} Review the extracted figures below before continuing.</p>
        ) : null}

        {(step === "financial-review" || step === "report-type") && upload ? (
          <ExtractionReview
            documentIds={upload.document_ids ?? [upload.document_id]}
            sourceLineConflicts={financialReview?.unresolved_source_line_conflicts ?? []}
            refreshRequired={sourceRefreshRequired}
            onRefreshRequiredChange={setSourceRefreshRequired}
            onSaved={async () => {
            const review = await postJson<FinancialReview>("/wizard/financial-review", {
              company_id: upload.company_id,
              source_document_ids: upload.document_ids ?? [upload.document_id],
              confirmed_annual_pnl_periods: confirmedAnnualPnlPeriods,
            });
            setFinancialReview(review);
            setFinancialReconciliationOverrides(Object.fromEntries(review.conflicts.map((conflict) => [conflict.id, conflict.suggested_document_id])));
            if (hasUnresolvedFinancialReview(review)) setStep("financial-review");
          }} />
        ) : null}

        {step === "financial-review" && !sourceRefreshRequired && financialReview ? (
          <section className="wizard-card" aria-live="polite">
            <span className="eyebrow">Financial review needed</span>
            <h1>{financialReview.excel_formula_issues?.length
              ? "Check the Excel formula results"
              : financialReview.income_statement?.issues.length
              ? financialReview.income_statement?.alias_conflicts?.length
                ? "Confirm overlapping income statement captions"
                : "Check the income statement figures"
              : financialReview.unresolved_source_line_conflicts?.length
                ? "Check the extracted source lines"
                : financialReview.balance_sheet.issues.length || financialReview.cash_flow.issues.length
                  ? "Check the balance sheet and cash flow"
                : "Choose the source for overlapping figures"}</h1>
            <p>
              {financialReview.excel_formula_issues?.length
                ? "Some workbooks use a legacy format or have missing, erroneous or unverified formula results. Enable automatic calculation, fully recalculate and save as .xlsx in Excel, or upload a values-only copy. Upload the complete corrected batch of statements to continue."
                : financialReview.income_statement?.issues.length
                ? financialReview.income_statement?.alias_conflicts?.length
                  ? "Two or more captions that AccountIQ uses as alternatives contain different amounts, currencies or reporting dates. Report preparation is paused until the original pages confirm which line should be used."
                  : "Revenue less the absolute cost of sales should agree with reported gross profit. The linked source lines below do not reconcile, so report preparation is paused. Check the original pages and upload a clearer or corrected statement; AccountIQ cannot infer which figure is wrong."
                : financialReview.unresolved_source_line_conflicts?.length
                  ? "The same uploaded file contains different extracted values for one financial line and year. AccountIQ has withheld those figures from the analysis. Review the highlighted lines in the source review above, reclassify a duplicate as supporting information, or upload a clearer statement."
                  : financialReview.balance_sheet.issues.length || financialReview.cash_flow.issues.length
                    ? "The extracted accounting totals do not reconcile. Check the linked original pages and upload a clearer or corrected statement before preparing a report. If sources overlap, recheck your source choices first."
                  : "We found different values for the same financial year in more than one uploaded file. AccountIQ will use only the source you select below for each difference, and retain that source trail in the report. A choice can reveal a related calculation difference, such as EBITDA; we recheck the figures and keep this review open until the sources reconcile."}
              {financialReview.conflicts.length && financialReview.unresolved_source_line_conflicts?.length
                ? " There are also overlapping values between uploaded files; resolve both reviews before continuing."
                : null}
            </p>
            {financialReview.excel_formula_issues?.length ? (
              <div className="alert alert-error" role="alert">
                <strong>Workbooks requiring review</strong>
                <ul>
                  {financialReview.excel_formula_issues.map((issue) => (
                    <li key={issue.document_id}>
                      {issue.filename} — {issue.legacy_format
                        ? "Legacy workbook · save as .xlsx"
                        : issue.scan_failed
                        ? "Workbook could not be checked"
                        : `${issue.count} formula result(s) need review`}
                      {issue.cells.length ? (
                        <ul>{issue.cells.map((cell) => (
                          <li key={`${cell.sheet}!${cell.cell}`}>{cell.sheet} · {cell.cell} · {cell.reason}</li>
                        ))}</ul>
                      ) : null}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
            {financialReview.income_statement?.alias_conflicts?.length ? (
              <div className="alert alert-error" role="alert">
                <strong>Conflicting P&amp;L captions are withheld from report preparation</strong>
                <ul>
                  {financialReview.income_statement?.alias_conflicts?.map((conflict, index) => (
                    <li key={`${conflict.period}-${conflict.group}-${index}`}>
                      {conflict.period_label || conflict.period} · {conflict.label} · {conflict.reasons.join(", ")}: {conflict.source_rows.map((row) =>
                        `${row.source_filename} — ${row.raw_label} ${formatFinancialReviewValue(row.value, row.currency)}${row.source_page ? ` (page ${row.source_page})` : ""}`,
                      ).join("; ")}
                    </li>
                  ))}
                </ul>
                <p>Compare these lines with the linked original pages. Correct the extraction or upload a statement with one unambiguous caption; AccountIQ will not select one automatically.</p>
              </div>
            ) : null}
            {financialReview.conflicts.some((conflict) => !conflict.resolved) ? (
              <p className="alert alert-info" role="status">
                The figures and calculated ratios below show the last checked source choices. After changing a source, press “Continue with selected figures” to recheck and refresh the analysis. AccountIQ will keep this review open if a choice reveals another difference.
              </p>
            ) : null}
            {financialReview.unresolved_source_line_conflicts?.length ? (
              <div className="alert alert-error" role="alert">
                <strong>Conflicting figures are not included in the analysis</strong>
                <ul>
                  {financialReview.unresolved_source_line_conflicts.map((conflict) => (
                    <li key={conflict.id}>
                      {conflict.filename} · {conflict.row_label} · {conflict.period}: {conflict.source_lines.map((line) =>
                        `${line.raw_label} ${formatFinancialReviewValue(line.value, line.currency)}${line.source_page ? ` (page ${line.source_page})` : ""}`,
                      ).join("; ")}
                    </li>
                  ))}
                </ul>
                <p>The values above are normalized for comparison. The expanded source review shows the interpreted currency and scale beside the extracted lines.</p>
                <p>Check each highlighted line against the original page, then recheck the figures.</p>
              </div>
            ) : null}
            <div className="upload-guidance-panel">
              <div>
                <span className="eyebrow">Balance sheet classification</span>
                <p>
                  {financialReview.balance_sheet.ready
                      ? "The core balance-sheet lines are classified and no review warnings were found."
                      : "Some balance-sheet items remain unverified. Check the differences, missing lines and source cautions below. Failed accounting totals pause report preparation."}
                </p>
              </div>
              {financialReview.balance_sheet.issues.length + financialReview.balance_sheet.warnings.length > 0 ? (
                <ul>
                  {[...financialReview.balance_sheet.issues, ...financialReview.balance_sheet.warnings].map((message) => (
                    <li key={message}>{message}</li>
                  ))}
                </ul>
              ) : null}
            </div>
            {financialReview.cash_flow.periods.length ? (
              <div className="upload-guidance-panel" aria-label="Cash flow review">
                <div>
                  <span className="eyebrow">Cash flow reconciliation</span>
                  <p>
                    {financialReview.cash_flow.ready
                      ? "All extracted cash-flow lines are complete and the reported cash movement reconciles."
                      : "We could not confirm a complete cash-flow reconciliation. Missing lines remain limitations in the draft. Failed activity totals pause report preparation."}
                  </p>
                </div>
                {financialReview.cash_flow.issues.length + financialReview.cash_flow.warnings.length ? (
                  <ul>
                    {[...financialReview.cash_flow.issues, ...financialReview.cash_flow.warnings].map((message) => <li key={message}>{message}</li>)}
                  </ul>
                ) : null}
              </div>
            ) : null}
            {financialReview.conflicts.length ? <div className="report-table-wrap" role="region" aria-label="Conflicting financial sources" tabIndex={0}>
              <table>
                <thead>
                  <tr>
                    <th>Financial line</th>
                    <th>Financial year</th>
                    <th>Source to use</th>
                  </tr>
                </thead>
                <tbody>
                  {financialReview.conflicts.map((conflict) => (
                    <tr key={conflict.id}>
                      <td>{conflict.row_label}</td>
                      <td>{conflict.period}</td>
                      <td>
                        <label htmlFor={`financial-conflict-${conflict.id}`} className="sr-only">
                          Choose a source for {conflict.row_label} in {conflict.period}
                        </label>
                        <select
                          id={`financial-conflict-${conflict.id}`}
                          value={financialReconciliationOverrides[conflict.id] ?? conflict.suggested_document_id}
                          onChange={(event) =>
                            setFinancialReconciliationOverrides((current) => ({
                              ...current,
                              [conflict.id]: Number(event.target.value),
                            }))
                          }
                        >
                          {conflict.sources.map((source) => (
                            <option key={source.document_id} value={source.document_id}>
              {source.filename} — {formatFinancialReviewValue(source.value, source.currency)}{source.source_page ? ` · page ${source.source_page}` : ""}
                            </option>
                          ))}
                        </select>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div> : null}
            <div className="wizard-actions">
              <button className="button button-secondary" onClick={financialReview.excel_formula_issues?.length ? replaceFormulaWorkbook : reset}>
                Upload different statements
              </button>
              <button type="button" className="button button-primary" disabled={loading || Boolean(financialReview.excel_formula_issues?.length) || Boolean(financialReview.unresolved_source_line_conflicts?.length) || (hasStatementArithmeticIssues(financialReview) && !financialReview.conflicts.some((conflict) => !conflict.resolved))} onClick={() => void confirmFinancialSources()}>
                {loading
                  ? "Rechecking figures…"
                  : financialReview.excel_formula_issues?.length
                    ? "Upload a corrected workbook to continue"
                  : hasStatementArithmeticIssues(financialReview) && financialReview.conflicts.some((conflict) => !conflict.resolved)
                    ? "Recheck selected figures →"
                    : hasStatementArithmeticIssues(financialReview)
                      ? "Upload a clearer statement to continue"
                      : "Continue with selected figures →"}
              </button>
            </div>
          </section>
        ) : null}

        {step === "report-type" && !sourceRefreshRequired ? (
          <section className="wizard-card">
            <h1>Choose your report</h1>
            <p className="wizard-note">Business: <strong>{businessName}</strong></p>
            <p className="wizard-note">
              {pilotMode
                ? "This private pilot covers an indicative valuation with operator review. Bank credit papers are outside the current pilot."
                : "Understand what your business could be worth, or prepare a borrowing request for a lender. Both reports use the accounts you have just uploaded."}
            </p>
            <div className="alert alert-info">
              <strong>What supports your report</strong>
              <p>
                Your accounts provide the financial history. Your answers and available public sources
                provide the business context. The report identifies its sources and labels assumptions.
                Remembered account classifications help read future uploads; they are not market valuation benchmarks.
              </p>
            </div>
            {financialReview?.currency_review && !financialReview.currency_review.ready ? (
              <div role="alert" className="alert alert-error">
                <strong>Confirm one NZD reporting currency</strong>
                <p>{financialReview.currency_review.message}</p>
                {financialReview.currency_review.currencies.length ? (
                  <p>Detected currencies: {financialReview.currency_review.currencies.join(", ")}.</p>
                ) : null}
                {financialReview.currency_review.unidentified_sources?.length ? (
                  <p>Currency needs review for: {financialReview.currency_review.unidentified_sources.map((source) => source.filename).join(", ")}.</p>
                ) : null}
                <p>Use the open “Review extracted figures and currency” panel above to check the original files. Confirm NZD only when the source supports it; otherwise upload a complete NZD translation.</p>
              </div>
            ) : null}
            {financialReview?.unit_review && !financialReview.unit_review.ready ? (
              <div role="alert" className="alert alert-error">
                <strong>Confirm one safe reporting scale</strong>
                <p>{financialReview.unit_review.message}</p>
                {financialReview.unit_review.unidentified_sources.length ? (
                  <p>Scale needs confirmation for: {financialReview.unit_review.unidentified_sources.map((source) => source.filename).join(", ")}.</p>
                ) : null}
                {financialReview.unit_review.conflicting_sources.length ? (
                  <p>Different scales were found in: {financialReview.unit_review.conflicting_sources.map((source) => source.filename).join(", ")}.</p>
                ) : null}
                <p>Use the open “Review extracted figures, currency and scale” panel above. AccountIQ keeps financial calculations and report preparation unavailable until each source scale is confirmed.</p>
              </div>
            ) : null}
            {financialReview?.numeric_review?.ready === false && <div role="alert" className="alert alert-error">
              <strong>Check an extracted amount</strong>
              <p>{financialReview.numeric_review.message}</p>
              <ul>{financialReview.numeric_review.sources.map((source, index) => <li key={index}>
                {source.row_key.replaceAll("_", " ")} · {source.period} · {source.document_id && source.source_page
                  ? <a href={`/api/backend/wizard/document/${source.document_id}/source#page=${source.source_page}`} target="_blank" rel="noreferrer">{source.filename}, page {source.source_page}</a>
                  : source.filename}
              </li>)}</ul>
            </div>}
            {financialReview?.document_identity_review?.filter((item) => item.status === "needs_confirmation").map((item) => (
              <div key={item.document_id} className="alert alert-warning" role="alert">
                <strong>Check which business this statement belongs to</strong>
                <p>
                  AccountIQ found “{item.detected_entity_name}” on {item.source_page ? (
                    <a href={`/api/backend/wizard/document/${item.document_id}/source#page=${item.source_page}`} target="_blank" rel="noreferrer">page {item.source_page} of {item.filename}</a>
                  ) : item.filename}. You entered “{item.business_name}”. Confirm a relationship only if these accounts support the selected business. If they do not, go back and replace the statement.
                </p>
                <label className="identity-confirmation-choice" htmlFor={`identity-relationship-${item.document_id}`}>
                  <input
                    id={`identity-relationship-${item.document_id}`}
                    type="checkbox"
                    checked={identityRelationships[item.document_id] === "same_business_other_name"}
                    disabled={loading}
                    onChange={(event) => setIdentityRelationships((current) => ({
                      ...current,
                      [item.document_id]: event.target.checked ? "same_business_other_name" : "",
                    }))}
                  />
                  I reviewed the linked source page and verified these are accounts for the same business under another legal or trading name.
                </label>
                <p className="field-hint">
                  Parent, subsidiary, group or predecessor accounts cannot be used here. Replace them with statements for this business.
                </p>
                <button
                  type="button"
                  className="button button-secondary"
                  disabled={loading || !identityRelationships[item.document_id]}
                  onClick={() => void confirmDocumentIdentity(item)}
                >
                  Confirm same-business name difference
                </button>
              </div>
            ))}
            {financialReview?.document_identity_review?.filter((item) => item.status === "not_detected").map((item) => (
              <div key={item.document_id} className="alert alert-warning" role="status">
                <strong>Check the statement business name</strong>
                <p>
                  AccountIQ could not identify a legal entity near the cover or a financial-statement heading in {item.source_page ? (
                    <a href={`/api/backend/wizard/document/${item.document_id}/source#page=${item.source_page}`} target="_blank" rel="noreferrer">{item.filename}</a>
                  ) : (
                    <a href={`/api/backend/wizard/document/${item.document_id}/source`} target="_blank" rel="noreferrer">{item.filename}</a>
                  )}. Check the original before continuing. Any report will carry this source-identity limitation.
                </p>
              </div>
            ))}
            {financialReview?.balance_sheet.periods.length ? (
              <div className="upload-guidance-panel" aria-label="Balance sheet review">
                <div>
                  <span className="eyebrow">Balance sheet review</span>
                  <p>
                    {financialReview.balance_sheet.ready
                      ? "Core balance-sheet lines are available for valuation and credit analysis; any available reconciliation checks passed."
                      : "Some balance-sheet items remain unverified. Missing lines, residual differences and other review notes are listed below and remain visible in the draft."}
                  </p>
                </div>
                {financialReview.balance_sheet.issues.length + financialReview.balance_sheet.warnings.length ? (
                  <ul>
                    {[...financialReview.balance_sheet.issues, ...financialReview.balance_sheet.warnings].map((message) => (
                      <li key={message}>{message}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ) : null}
            {financialReview?.cash_flow.periods.length ? (
              <div className="upload-guidance-panel" aria-label="Cash flow analysis">
                <div>
                  <span className="eyebrow">Cash flow analysis</span>
                  <p>
                    {financialReview.cash_flow.ready
                      ? "The extracted cash-flow statement is complete and its activity lines reconcile to reported cash movement."
                      : "A complete cash-flow reconciliation could not be confirmed. Any missing lines or differences stay visible as limits on the cash-flow analysis."}
                  </p>
                </div>
                {financialReview.cash_flow.issues.length + financialReview.cash_flow.warnings.length ? (
                  <ul>
                    {[...financialReview.cash_flow.issues, ...financialReview.cash_flow.warnings].map((message) => <li key={message}>{message}</li>)}
                  </ul>
                ) : null}
              </div>
            ) : null}
            {needsSourceConfirmation(financialReview) ? null : (<>
              <div className="report-availability-note">
                <strong>Explore your financial forecast</strong>
                <p>Use the three-year scenario model to test income, cash flow and selected balance-sheet assumptions. It can be exported to Excel or attached to an eligible report.</p>
                <button className="button button-secondary" type="button" onClick={() => setScenarioOpenRequest((current) => current + 1)}>
                  Open financial scenario model
                </button>
              </div>
              <ReportTypePicker
                pilotMode={pilotMode}
                allowByArrangement={Boolean(user.is_admin) || testCheckout}
                checkoutOpen={checkoutOpen}
                selected={reportType}
                onSelect={setReportType}
                readiness={financialReview?.readiness}
              />
            </>)}
            {documentIdentityNeedsConfirmation ? null : financialReview?.unit_review?.ready === false ? (
              <div className="alert alert-info" role="status">
                <strong>Confirm the source scale before checking report readiness</strong>
                <p>Some financial lines have been extracted, but AccountIQ cannot safely assess missing inputs or calculate ratios until you confirm the scale shown on the original statements.</p>
              </div>
            ) : selectedReportReadiness ? (
              <section
                className={selectedReportReadiness.ready ? "report-readiness-panel ready" : "report-readiness-panel needs-info"}
                aria-live="polite"
                aria-labelledby="report-readiness-title"
              >
                <div>
                  <span className="eyebrow">
                    {selectedReportReadiness.ready
                      ? selectedReportReadiness.requires_maintenance_capex_confirmation
                        ? "DCF input needed"
                        : selectedReportReadiness.requires_debt_confirmation || selectedReportReadiness.requires_cash_confirmation
                        ? "Balance confirmation needed"
                        : "Ready to prepare"
                      : "More information needed"}
                  </span>
                  <h2 id="report-readiness-title">
                    {selectedReportReadiness.ready
                      ? selectedReportReadiness.requires_maintenance_capex_confirmation
                        ? "Provide supported replacement spending before the DCF is calculated"
                        : selectedReportReadiness.requires_debt_confirmation || selectedReportReadiness.requires_cash_confirmation
                        ? `Confirm ${selectedReportReadiness.requires_debt_confirmation && selectedReportReadiness.requires_cash_confirmation ? "debt and cash" : selectedReportReadiness.requires_debt_confirmation ? "debt" : "cash"} before we calculate equity value`
                        : "The uploaded financials can support this report"
                      : "Add the missing financial information before continuing"}
                  </h2>
                  {selectedReportReadiness.issues.length ? (
                    <p>
                      This report needs {describeReadinessIssues(selectedReportReadiness.issues)} from the uploaded
                      statements. AccountIQ will not fill these gaps with assumptions.
                    </p>
                  ) : selectedReportReadiness.requires_maintenance_capex_confirmation ? (
                    <p>
                      No depreciation or amortisation was reported for the selected DCF base period.
                      In the additional evidence step, provide a typical annual replacement-spending
                      amount and the asset register, replacement plan or other support. The DCF will
                      not treat missing reinvestment as zero.
                    </p>
                  ) : selectedReportReadiness.requires_debt_confirmation || selectedReportReadiness.requires_cash_confirmation ? (
                    <p>
                      The earnings support is available. {selectedReportReadiness.requires_debt_confirmation
                        ? selectedReportReadiness.debt_periods?.length
                          ? "Borrowing lines were found, but they do not establish a complete interest-bearing debt total."
                          : "No interest-bearing debt line was identified in the latest balance sheet."
                        : "A cash balance was not identified in the latest balance sheet."}{" "}
                      {selectedReportReadiness.requires_debt_confirmation && selectedReportReadiness.requires_cash_confirmation
                        ? "Check the accounts and debt schedule, then confirm both balances in the valuation details. Enter $0 only for a balance you have verified is nil."
                        : selectedReportReadiness.requires_debt_confirmation
                          ? "Check the latest accounts or debt schedule and confirm the total in the valuation details. Enter $0 only if you have verified there are no borrowings."
                          : "Confirm the cash balance in the valuation details, or enter $0 only if you have verified there is no cash."}
                    </p>
                  ) : (
                    <p>
                      The core financial information is present. The items below are not required to
                      start, but obtaining them will make the final report more useful and easier to
                      support with an adviser or lender.
                    </p>
                  )}
                </div>
                {selectedReadinessGuidance ? (
                  <aside
                    className="report-readiness-notes"
                    role="note"
                    aria-label={selectedReadinessGuidance.title}
                  >
                    <strong>{selectedReadinessGuidance.title}</strong>
                    <p>{selectedReadinessGuidance.summary}</p>
                    <p>{selectedReadinessGuidance.nextStep}</p>
                  </aside>
                ) : null}
                {selectedReportReadiness.warnings.length ? (
                  <div className="report-readiness-notes">
                    <strong>Current limitations</strong>
                    <ul>
                      {selectedReportReadiness.warnings.map((warning) => (
                        <li key={warning}>{warning}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                {selectedReportReadiness.annual_pnl_confirmation_periods?.length ? (
                  <fieldset className="report-readiness-notes annual-pnl-confirmations">
                    <legend>Confirm P&amp;L coverage</legend>
                    <p>
                      These statements show a date but do not say how many months the P&amp;L covers.
                      Confirm only if each figure covers a complete financial year. Leave it unchecked
                      and upload annual accounts if the figures are monthly, quarterly or year-to-date.
                    </p>
                    {selectedReportReadiness.annual_pnl_confirmation_periods.map((period) => {
                      const checked = confirmedAnnualPnlPeriods.some(
                        (item) => item.period === period.period && item.label === period.label,
                      );
                      return (
                        <label className="annual-pnl-confirmation" key={`${period.period}:${period.label}`}>
                          <input
                            type="checkbox"
                            checked={checked}
                            disabled={savingAnnualPnlConfirmation}
                            onChange={(event) => void updateAnnualPnlConfirmation(period, event.currentTarget.checked)}
                          />
                          <span>
                            <strong>{period.label}</strong>
                            <small>Internal period: {period.period}</small>
                          </span>
                        </label>
                      );
                    })}
                    {savingAnnualPnlConfirmation ? <small>Saving and rechecking these figures…</small> : null}
                  </fieldset>
                ) : null}
                <div className="report-readiness-follow-up">
                    <strong>{selectedReportReadiness.requires_maintenance_capex_confirmation ? "Required inputs and follow-up" : "Information that will strengthen the output"}</strong>
                  <ul>
                    {selectedReportReadiness.follow_up_items.map((item) => (
                      <li key={item.label}>
                        <span>{item.label}</span>
                        <small>{item.impact}</small>
                      </li>
                    ))}
                  </ul>
                </div>
                {!selectedReportReadiness.ready ? (
                  <button type="button" className="button button-secondary" onClick={startAdditionalUpload}>
                    Upload more financial statements
                  </button>
                ) : null}
              </section>
            ) : null}
            {!reportType ? (
              <p id="report-continue-help">Select an available report to continue.</p>
            ) : selectedReportReadiness?.ready === false ? (
              <p id="report-continue-help">Review the missing information above or upload more statements before continuing.</p>
            ) : null}
            <div className="wizard-actions">
              <button className="button button-secondary" onClick={() => setStep("upload")}>
                {"<- Back"}
              </button>
              <button
                className="button button-primary"
                onClick={() => setStep("intake")}
                aria-describedby={!reportType || selectedReportReadiness?.ready === false ? "report-continue-help" : undefined}
                disabled={!reportType || needsSourceConfirmation(financialReview) || selectedReportReadiness?.ready === false || savingAnnualPnlConfirmation}
              >
                Continue -&gt;
              </button>
            </div>
          </section>
        ) : null}

        {step === "intake" && reportType && upload ? (
          <section className="wizard-card">
            <h1>Tell us about the business</h1>
            <IntakeForm
              reportType={reportType}
              companyId={upload.company_id}
              demoMode={upload.demo_mode}
              publicSourceChoiceRequired={financialReview?.generation_mode === "evidence" && !upload.demo_mode}
              reportReadiness={selectedReportReadiness}
              initialDraft={intakeDrafts[reportType]}
              onDraftChange={(draft) =>
                setIntakeDrafts((current) => ({
                  ...current,
                  [reportType]: { ...current[reportType], ...draft },
                }))
              }
              onAddDocuments={startAdditionalUpload}
              onBack={() => setStep("report-type")}
              onSubmit={reviewAdditionalAnswers}
              loading={loading}
            />
          </section>
        ) : null}

        {step === "interview" && reportType && upload && intakeDrafts[reportType]?.preparedAnswers ? (
          <AdaptiveInterview
            companyId={upload.company_id} reportType={reportType}
            sourceDocumentIds={interviewDocumentIds} overrides={financialReconciliationOverrides}
            confirmedAnnualPnlPeriods={confirmedAnnualPnlPeriods}
            baseAnswers={intakeDrafts[reportType]!.preparedAnswers!}
            initial={intakeDrafts[reportType]?.interview} initialGroup={intakeDrafts[reportType]?.interviewGroup}
            previous={Object.entries(intakeDrafts).find(([key]) => key !== reportType)?.[1]?.interview}
            onChange={(interview, interviewGroup) => setIntakeDrafts((current) => ({ ...current, [reportType]: { ...current[reportType], interview, interviewGroup } }))}
            onBack={() => setStep("intake")} onSubmit={generateReport} loading={loading}
          />
        ) : null}

        {step === "status" && reportId ? (
          <>
            <ReportStatusCard
              reportId={reportId}
              userEmail={user.email}
              operatorMode={Boolean(user.is_admin)}
              onAddDocuments={startAdditionalUpload}
              onReuseAccounts={() => reuseAccounts()}
              onReviewDetails={() => reuseAccounts(true)}
              reusingAccounts={loading}
            />
            <button className="button button-secondary wizard-reset" onClick={reset}>
              Upload another -&gt;
            </button>
          </>
        ) : null}
        </div>
      </main>
    </>
  );
}
