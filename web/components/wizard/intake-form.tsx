"use client";

import { FormEvent, useEffect, useRef, useState } from "react";

import { apiFetch, postJson } from "@/lib/api-client";
import { ProfileAdjustmentNotes } from "@/components/wizard/profile-adjustment-notes";
import { ProfileContextPicker } from "@/components/wizard/profile-context-picker";
import { describeReadinessIssues } from "@/lib/report-readiness";
import type { Interview } from "@/components/wizard/adaptive-interview";
import type {
  ReportReadiness,
  WizardReportType,
} from "@/components/wizard/report-type-picker";

type EbitdaAdjustment = {
  id: number;
  label: string;
  amount: number;
  rationale: string | null;
};

export type NormalisationRow = {
  id: string;
  label: string;
  amount: string;
  rationale: string;
};

type ProfileStatus = {
  sections_complete: number;
  total: number;
};

type ValuationIndustries = {
  as_of_date: string;
  geography: string;
  industries: string[];
};

type ValuationStage = "questions" | "earnings-review";
type CreditStage = "research-hints" | "facility-questions";

export type IntakeDraft = {
  interview?: Interview;
  interviewGroup?: number;
  preparedAnswers?: Record<string, unknown>;
  valuationStage?: ValuationStage;
  valuationAnswers?: Record<string, unknown>;
  valuationReviewAnswers?: Record<string, unknown>;
  normalisations?: NormalisationRow[];
  creditStage?: CreditStage;
  creditAnswers?: Record<string, unknown>;
};

type IntakeFormProps = {
  reportType: WizardReportType;
  companyId: number;
  demoMode?: boolean;
  publicSourceChoiceRequired?: boolean;
  reportReadiness?: ReportReadiness;
  initialDraft?: IntakeDraft;
  onDraftChange?: (draft: IntakeDraft) => void;
  onAddDocuments?: () => void;
  onBack: () => void;
  onSubmit: (answers: Record<string, unknown>) => void;
  loading: boolean;
};

const valuationAnswerLabels: Record<string, Record<string, string>> = {
  valuation_purpose: {
    understand_value: "Understand what the business may be worth",
    sale_or_transaction: "Prepare for a sale or transaction",
    shareholder_or_employee_scheme: "Shareholder or employee share scheme",
    succession_planning: "Succession or estate planning",
    finance_or_investment: "Finance or investment discussions",
    other: "Another reason",
  },
  owner_dependency: {
    independent: "Yes - a management team runs it",
    shared: "Mostly - responsibility is shared",
    important: "An owner or key person is important day to day",
    critical: "The business depends heavily on an owner or key person",
    unknown: "Not sure",
  },
  customer_concentration: {
    under_10: "Less than 10%",
    "10_to_25": "10% to 25%",
    over_25: "More than 25%",
    consumer_or_diversified: "Consumer or highly diversified revenue",
    unknown: "Not sure",
  },
  revenue_quality: {
    mostly_contract: "Mostly contracted or recurring",
    mixed: "A mix of recurring and one-off work",
    mostly_one_off: "Mostly one-off or transactional",
    unknown: "Not sure",
  },
  revenue_outlook: {
    lower: "Likely lower than today",
    steady: "Broadly steady",
    modest_growth: "Modest growth",
    strong_growth: "Strong growth backed by pipeline or contracts",
    not_sure: "Not sure - use my financial history",
  },
};

const valuationAnswerSummary = [
  ["valuation_purpose", "Purpose"],
  ["owner_dependency", "Owner or key-person dependency"],
  ["customer_concentration", "Largest customer"],
  ["revenue_quality", "Revenue predictability"],
  ["revenue_outlook", "Revenue outlook"],
] as const;

const valuationRequiredAnswers = [
  { name: "valuation_purpose", label: "Purpose", missingLabel: "what the valuation is for" },
  {
    name: "owner_dependency",
    label: "Owner or key-person dependency",
    missingLabel: "how dependent the business is on an owner or key person",
  },
  { name: "customer_concentration", label: "Largest customer", missingLabel: "customer concentration" },
  { name: "revenue_quality", label: "Revenue predictability", missingLabel: "revenue quality" },
  { name: "revenue_outlook", label: "Revenue outlook", missingLabel: "the next 12-24 month outlook" },
] as const;

const valuationOptionalSummary = [
  ["company_website", "Business website"],
  ["company_location", "Main location"],
  ["public_source_urls", "Helpful public links"],
  ["private_context", "Private valuation context"],
  ["damodaran_industry", "Valuation industry for review"],
  ["damodaran_industry_rationale", "Industry selection reason"],
] as const;

const valuationOptionalMoneyOverrides = [
  ["replacement_manager_cost", "Replacement manager cost"],
  ["owner_remuneration_replaced", "Owner remuneration being replaced"],
  ["debt_override", "Interest-bearing debt at valuation date"],
  ["cash_override", "Cash at valuation date"],
  ["surplus_assets", "Surplus or non-operating assets"],
] as const;

const creditSecurityLabels: Record<string, string> = {
  general_security: "General security over the business",
  fleet: "Fleet / vehicles / equipment",
  property: "Property security",
  fleet_and_property: "Fleet and property security",
  general_security_and_guarantee: "General security plus guarantee",
  unsecured: "No specific security identified",
  other: "Other security package",
};

const creditRepaymentProfileLabels: Record<string, string> = {
  principal_and_interest: "Principal and interest",
  interest_only: "Interest only",
  interest_only_then_amortising: "Interest only, then amortising",
};

const creditAnswerSummary = [
  ["company_website", "Business website"],
  ["company_location", "Main location"],
  ["public_source_urls", "Helpful public links"],
  ["borrower_structure", "Borrower / ownership structure"],
] as const;

const creditRequiredAnswers = [
  { name: "loan_purpose", label: "Loan purpose", missingLabel: "what the debt is for" },
  { name: "amount_requested", label: "Facility amount", missingLabel: "the facility amount requested" },
  { name: "proposed_term_years", label: "Term of debt", missingLabel: "the term of debt" },
  {
    name: "conservative_funding_cost_pct",
    label: "Conservative funding cost",
    missingLabel: "the conservative funding cost",
  },
  { name: "lvr_percent", label: "LVR / advance rate", missingLabel: "the LVR or advance-rate assumption" },
  { name: "security_package", label: "Security", missingLabel: "what security is available" },
  { name: "repayment_profile", label: "Repayment profile", missingLabel: "the repayment profile" },
] as const;

const creditCovenantPackageLabels: Record<string, string> = {
  light_touch: "Light touch",
  balanced: "Balanced",
  more_control: "More protective",
};

const creditCovenantPackageDescriptions: Record<string, string> = {
  light_touch: "Use the core controls only where the credit risk is straightforward.",
  balanced: "Use the normal SME lender package for serviceability, leverage, reporting and collateral monitoring.",
  more_control: "Add extra controls where risk needs tighter monitoring or more mitigation.",
};

const creditCovenantPackageDefaults: Record<string, string[]> = {
  light_touch: ["min_dscr", "max_senior_leverage", "information_reporting"],
  balanced: [
    "min_dscr",
    "min_interest_cover",
    "max_senior_leverage",
    "distribution_lockup",
    "information_reporting",
    "collateral_reporting",
  ],
  more_control: [
    "min_dscr",
    "min_interest_cover",
    "max_senior_leverage",
    "liquidity_minimum",
    "no_additional_debt",
    "distribution_lockup",
    "capex_controls",
    "information_reporting",
    "collateral_reporting",
    "borrowing_base_reporting",
  ],
};

const creditCovenantOptions = [
  {
    value: "min_dscr",
    label: "Minimum DSCR",
    help: "Requires cash earnings to cover interest and scheduled principal.",
  },
  {
    value: "min_interest_cover",
    label: "Minimum EBITDA interest cover",
    help: "This draft uses EBITDA ÷ proposed cash interest. Confirm the lender's contractual covenant definition.",
  },
  {
    value: "max_senior_leverage",
    label: "Maximum senior leverage",
    help: "Limits debt relative to EBITDA.",
  },
  {
    value: "liquidity_minimum",
    label: "Minimum liquidity",
    help: "Adds a cash or undrawn-headroom early warning test.",
  },
  {
    value: "no_additional_debt",
    label: "No additional debt",
    help: "Restricts new borrowings without lender consent.",
  },
  {
    value: "distribution_lockup",
    label: "Distribution lock-up",
    help: "Stops discretionary distributions when coverage becomes tight.",
  },
  {
    value: "capex_controls",
    label: "Capex / asset-disposal controls",
    help: "Controls unbudgeted capex or asset sales.",
  },
  {
    value: "information_reporting",
    label: "Information reporting",
    help: "Requires management accounts, annual accounts and compliance certificates.",
  },
  {
    value: "collateral_reporting",
    label: "Collateral reporting",
    help: "Requires AR/AP/stock aging, asset values and insurance evidence where relevant.",
  },
  {
    value: "borrowing_base_reporting",
    label: "Borrowing-base reporting",
    help: "Tracks eligible collateral for working-capital or asset-backed facilities.",
  },
] as const;

const multiValueIntakeFields = new Set(["selected_covenants"]);

function toAnswerValue(value: FormDataEntryValue): string | number {
  const text = String(value).trim();
  if (text === "") return "";
  const numberValue = Number(text);
  return Number.isFinite(numberValue) && /^-?\d+(\.\d+)?$/.test(text) ? numberValue : text;
}

function answersFromFormData(
  formData: FormData,
  { includeEmpty = false }: { includeEmpty?: boolean } = {},
): Record<string, unknown> {
  const answers: Record<string, unknown> = {};
  const keys = new Set(Array.from(formData.keys()));

  for (const key of keys) {
    const values = formData.getAll(key);
    if (values.length > 1 || multiValueIntakeFields.has(key)) {
      const list = values
        .map((value) => toAnswerValue(value))
        .filter((answer) => answer !== "" || includeEmpty);
      if (list.length || includeEmpty) answers[key] = list;
      continue;
    }

    const answer = toAnswerValue(values[0]);
    if (answer !== "" || includeEmpty) answers[key] = answer;
  }

  return answers;
}

function normaliseCreditCovenantPackageLevel(value: unknown): string {
  const level = String(value ?? "").trim();
  return creditCovenantPackageDefaults[level] ? level : "balanced";
}

function selectedCreditCovenantsFromDraft(answers: Record<string, unknown>): string[] {
  const rawSelection = answers.selected_covenants;
  const selected = Array.isArray(rawSelection)
    ? rawSelection.map((item) => String(item)).filter((item) => creditCovenantOptions.some((option) => option.value === item))
    : typeof rawSelection === "string"
      ? rawSelection
          .split(/[\n,]+/)
          .map((item) => item.trim())
          .filter((item) => creditCovenantOptions.some((option) => option.value === item))
      : [];
  if (selected.length) return selected;
  return creditCovenantPackageDefaults[normaliseCreditCovenantPackageLevel(answers.covenant_package_level)];
}

function valuationAnswerText(name: string, value: unknown): string {
  const raw = String(value ?? "");
  if (!raw) return "Not answered";
  return valuationAnswerLabels[name]?.[raw] ?? raw;
}

function valuationOptionalAnswerText(name: string, value: unknown): string {
  if (name === "public_source_urls") {
    const links = Array.isArray(value)
      ? value.map((item) => String(item).trim())
      : String(value ?? "")
          .split(/[\n,]+/)
          .map((item) => item.trim());
    return links.filter(Boolean).join("; ");
  }
  return String(value ?? "").trim();
}

function isLocalOrPrivateHost(hostname: string): boolean {
  const host = hostname.toLowerCase().replace(/^\[|\]$/g, "");
  if (host === "localhost" || host.endsWith(".localhost") || host.endsWith(".local")) return true;
  if (host.includes(":")) {
    return (
      host === "::1" ||
      host === "0:0:0:0:0:0:0:1" ||
      host.startsWith("fe80:") ||
      host.startsWith("fc") ||
      host.startsWith("fd")
    );
  }

  const ipv4Match = host.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (!ipv4Match) return false;
  const octets = ipv4Match.slice(1).map((part) => Number(part));
  if (octets.some((octet) => !Number.isInteger(octet) || octet < 0 || octet > 255)) return true;
  const [first, second] = octets;
  return (
    first === 0 ||
    first === 10 ||
    first === 127 ||
    (first === 169 && second === 254) ||
    (first === 172 && second >= 16 && second <= 31) ||
    (first === 192 && second === 168) ||
    first >= 224
  );
}

function normaliseOptionalPublicUrl(value: unknown, fieldLabel: string): { url: string; error?: string } {
  const raw = String(value ?? "").trim();
  if (!raw) return { url: "" };
  if (raw.length > 2048) return { url: "", error: `${fieldLabel} is too long.` };

  const candidate = raw.includes("://") ? raw : `https://${raw}`;
  if (candidate.length > 2048) return { url: "", error: `${fieldLabel} is too long.` };
  let parsed: URL;
  try {
    parsed = new URL(candidate);
  } catch {
    return { url: "", error: `${fieldLabel} must be a valid website or public URL.` };
  }

  const host = parsed.hostname.toLowerCase();
  const isHttp = parsed.protocol === "http:" || parsed.protocol === "https:";
  if (!isHttp || !host || /\s/.test(candidate)) {
    return { url: "", error: `${fieldLabel} must be a valid website or public URL.` };
  }
  if (isLocalOrPrivateHost(host)) {
    return { url: "", error: `${fieldLabel} must be a public website or public URL.` };
  }
  if (!host.includes(".")) {
    return { url: "", error: `${fieldLabel} must be a valid website or public URL.` };
  }

  return { url: candidate.replace(/\/+$/, "") };
}

function normalisePublicSourceUrls(value: unknown): { urls: string[]; error?: string } {
  if (value == null || value === "") return { urls: [] };

  const urls: string[] = [];
  const seen = new Set<string>();
  const candidates = Array.isArray(value)
    ? value.map((item) => String(item))
    : String(value).split(/[\n,]+/);
  if (!candidates.some((candidate) => candidate.trim())) return { urls: [] };

  for (const [index, candidate] of candidates.entries()) {
    const result = normaliseOptionalPublicUrl(candidate, `Helpful public link ${index + 1}`);
    if (result.error) return { urls: [], error: result.error };
    if (!result.url || seen.has(result.url)) continue;
    urls.push(result.url);
    seen.add(result.url);
  }

  if (urls.length > 10) {
    return { urls: [], error: "Helpful public links can include up to 10 URLs." };
  }

  return { urls };
}

function normaliseOptionalText(
  value: unknown,
  fieldLabel: string,
  maxLength: number,
): { text: string; error?: string } {
  const raw = String(value ?? "");
  if (!raw.trim()) return { text: "" };

  for (const character of raw) {
    if (character.charCodeAt(0) < 32 && !/\s/.test(character)) {
      return { text: "", error: `${fieldLabel} contains invalid characters.` };
    }
  }

  const text = raw.replace(/\s+/g, " ").trim();
  if (!text) return { text: "" };
  if (text.length > maxLength) return { text: "", error: `${fieldLabel} is too long.` };
  return { text };
}

function normaliseValuationSourceHints(answers: Record<string, unknown>): { answers: Record<string, unknown>; error?: string } {
  const normalised = { ...answers };

  const website = normaliseOptionalPublicUrl(normalised.company_website, "Business website");
  if (website.error) return { answers, error: website.error };
  if ("company_website" in normalised || website.url) normalised.company_website = website.url;

  const sourceLinks = normalisePublicSourceUrls(normalised.public_source_urls);
  if (sourceLinks.error) return { answers, error: sourceLinks.error };
  normalised.public_source_urls = sourceLinks.urls;
  normalised.public_source_unavailable = sourceLinks.urls.length || website.url
    ? false
    : normalised.public_source_unavailable === true || normalised.public_source_unavailable === "true";

  const location = normaliseOptionalText(normalised.company_location, "Main location", 120);
  if (location.error) return { answers, error: location.error };
  if ("company_location" in normalised || location.text) normalised.company_location = location.text;

  const privateContext = normaliseOptionalText(normalised.private_context, "Private valuation context", 1200);
  if (privateContext.error) return { answers, error: privateContext.error };
  if ("private_context" in normalised || privateContext.text) normalised.private_context = privateContext.text;

  const industry = normaliseOptionalText(normalised.damodaran_industry, "Valuation industry for review", 120);
  if (industry.error) return { answers, error: industry.error };
  if ("damodaran_industry" in normalised || industry.text) normalised.damodaran_industry = industry.text;
  const industryReason = normaliseOptionalText(normalised.damodaran_industry_rationale, "Industry selection reason", 600);
  if (industryReason.error) return { answers, error: industryReason.error };
  if ("damodaran_industry_rationale" in normalised || industryReason.text) {
    normalised.damodaran_industry_rationale = industry.text ? industryReason.text : "";
  }

  for (const [field, label, maxLength] of [
    ["business_address", "Business / premises address", 240],
    ["instructing_party", "Instructing party / intended recipient", 240],
    ["valuation_date", "Preferred valuation date", 40],
    ["source_information", "Source inventory", 1000],
    ["operations_and_services", "Operations and services", 1200],
    ["forecast_pipeline_evidence", "Forecast / pipeline support", 1200],
    ["premises_and_lease", "Premises / lease context", 800],
    ["management_continuity", "Management continuity", 800],
  ] as const) {
    const result = normaliseOptionalText(normalised[field], label, maxLength);
    if (result.error) return { answers, error: result.error };
    if (field in normalised || result.text) normalised[field] = result.text;
  }

  return { answers: normalised };
}

function creditOptionalAnswerText(name: string, value: unknown): string {
  if (name === "public_source_urls") return valuationOptionalAnswerText(name, value);
  return String(value ?? "").trim();
}

function normaliseCreditSourceHints(answers: Record<string, unknown>): { answers: Record<string, unknown>; error?: string } {
  const normalised = { ...answers };

  const website = normaliseOptionalPublicUrl(normalised.company_website, "Business website");
  if (website.error) return { answers, error: website.error };
  if ("company_website" in normalised || website.url) normalised.company_website = website.url;

  const sourceLinks = normalisePublicSourceUrls(normalised.public_source_urls);
  if (sourceLinks.error) return { answers, error: sourceLinks.error };
  normalised.public_source_urls = sourceLinks.urls;
  normalised.public_source_unavailable = sourceLinks.urls.length || website.url
    ? false
    : normalised.public_source_unavailable === true || normalised.public_source_unavailable === "true";

  const location = normaliseOptionalText(normalised.company_location, "Main location", 120);
  if (location.error) return { answers, error: location.error };
  if ("company_location" in normalised || location.text) normalised.company_location = location.text;

  const borrowerStructure = normaliseOptionalText(
    normalised.borrower_structure,
    "Borrower / ownership structure",
    300,
  );
  if (borrowerStructure.error) return { answers, error: borrowerStructure.error };
  if ("borrower_structure" in normalised || borrowerStructure.text) {
    normalised.borrower_structure = borrowerStructure.text;
  }

  for (const [field, label, maxLength] of [
    ["transaction_structure", "Transaction / group structure", 1000],
    ["ownership_and_sponsor", "Ownership and sponsor context", 800],
    ["acquisition_rationale", "Acquisition rationale", 1000],
    ["refinance_context", "Existing debt / refinance context", 800],
    ["facility_structure", "Facility structure", 800],
    ["security_structure", "Security and guarantee structure", 800],
    ["sponsor_bridge_security", "Sponsor bridge security", 600],
  ] as const) {
    const result = normaliseOptionalText(normalised[field], label, maxLength);
    if (result.error) return { answers, error: result.error };
    if (field in normalised || result.text) normalised[field] = result.text;
  }

  return { answers: normalised };
}

function IntakeEvidencePanel({
  reportType,
  readiness,
  onAddDocuments,
}: {
  reportType: WizardReportType;
  readiness?: ReportReadiness;
  onAddDocuments?: () => void;
}) {
  if (!readiness) return null;

  const isCredit = reportType === "bank_credit_paper";
  const requiresDebtConfirmation = !isCredit && readiness.requires_debt_confirmation;
  const requiresCashConfirmation = !isCredit && readiness.requires_cash_confirmation;
  const needsBridgeConfirmation = requiresDebtConfirmation || requiresCashConfirmation;
  const debtConfirmationText = readiness.debt_periods?.length
    ? "The latest balance sheet includes borrowing lines but does not establish a complete interest-bearing debt total."
    : "No interest-bearing debt line was identified in the latest balance sheet.";
  const heading = needsBridgeConfirmation
    ? requiresDebtConfirmation && requiresCashConfirmation
      ? "Confirm debt and cash before preparing the valuation"
      : requiresDebtConfirmation
        ? "Confirm existing debt before preparing the valuation"
        : "Confirm cash before preparing the valuation"
    : readiness.ready
    ? isCredit
      ? "Prepare a first-pass credit paper, or add lender evidence now"
      : "The valuation can be prepared from this upload"
    : isCredit
      ? "Add the missing financial information before preparing the credit paper"
      : "Add the missing financial information before preparing the valuation";
  const summary = needsBridgeConfirmation
    ? requiresDebtConfirmation && requiresCashConfirmation
      ? `The uploaded earnings support the valuation. ${debtConfirmationText} No cash line was identified either. Check the accounts and debt schedule, then confirm both balances below. Enter $0 only for a balance you have verified is nil. Both figures affect equity value.`
      : requiresDebtConfirmation
        ? `The uploaded earnings support the valuation. ${debtConfirmationText} Check the latest accounts or debt schedule and confirm the total below. Enter $0 only if you have verified there are no borrowings. Debt affects equity value.`
        : "The uploaded earnings support the valuation, but no cash line was identified for the latest balance sheet. Confirm the balance below, or enter $0 if there is no cash. This figure affects the equity value."
    : readiness.ready
    ? isCredit
      ? "The uploaded statements are enough for the initial calculations. The paper will remain screening-only until the lender evidence below is obtained and checked."
      : "The uploaded statements are enough to start. The items below will strengthen the valuation range and the support for maintainable earnings."
    : `AccountIQ needs ${describeReadinessIssues(readiness.issues)} before it can prepare a useful report. It will not fill these gaps with assumptions.`;

  return (
    <section
      className={`report-readiness-panel intake-support-panel ${readiness.ready ? "ready" : "needs-info"}`}
      aria-live="polite"
      aria-labelledby="intake-evidence-title"
    >
      <div>
        <span className="eyebrow">{readiness.ready ? "Evidence check" : "Required before continuing"}</span>
        <h2 id="intake-evidence-title">{heading}</h2>
        <p>{summary}</p>
      </div>
      {readiness.warnings.length ? (
        <div className="report-readiness-notes">
          <strong>Current limitations</strong>
          <ul>
            {readiness.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {readiness.follow_up_items.length ? (
        readiness.ready ? (
          <details className="intake-follow-up-details">
            <summary>
              See what would strengthen this {isCredit ? "credit paper" : "valuation"} ({readiness.follow_up_items.length})
            </summary>
            <div className="report-readiness-follow-up">
              <strong>{isCredit ? "Evidence to obtain for a stronger lender paper" : "Information that strengthens the valuation"}</strong>
              <ul>
                {readiness.follow_up_items.map((item) => (
                  <li key={item.label}>
                    <span>{item.label}</span>
                    <small>{item.impact}</small>
                  </li>
                ))}
              </ul>
            </div>
          </details>
        ) : (
          <div className="report-readiness-follow-up">
            <strong>{isCredit ? "Evidence to obtain for a stronger lender paper" : "Information that strengthens the valuation"}</strong>
            <ul>
              {readiness.follow_up_items.map((item) => (
                <li key={item.label}>
                  <span>{item.label}</span>
                  <small>{item.impact}</small>
                </li>
              ))}
            </ul>
          </div>
        )
      ) : null}
      {onAddDocuments ? (
        <div className="wizard-actions">
          <button type="button" className="button button-secondary" onClick={onAddDocuments}>
            Add supporting files
          </button>
        </div>
      ) : null}
    </section>
  );
}

export function IntakeForm({
  reportType,
  companyId,
  demoMode = false,
  publicSourceChoiceRequired = false,
  reportReadiness,
  initialDraft,
  onDraftChange,
  onAddDocuments,
  onBack,
  onSubmit,
  loading,
}: IntakeFormProps) {
  const formRef = useRef<HTMLFormElement>(null);
  const [normalisations, setNormalisations] = useState<NormalisationRow[]>(initialDraft?.normalisations ?? []);
  const [profileStatus, setProfileStatus] = useState<ProfileStatus | null>(null);
  const [valuationIndustries, setValuationIndustries] = useState<ValuationIndustries | null>(null);
  const [valuationIndustriesError, setValuationIndustriesError] = useState("");
  const [industryRequest, setIndustryRequest] = useState(0);
  const [reviewedIndustry, setReviewedIndustry] = useState(String(initialDraft?.valuationAnswers?.damodaran_industry ?? ""));
  const [industryRationale, setIndustryRationale] = useState(String(initialDraft?.valuationAnswers?.damodaran_industry_rationale ?? ""));
  const [valuationStage, setValuationStage] = useState<ValuationStage>(initialDraft?.valuationStage ?? "questions");
  const [valuationAnswers, setValuationAnswers] = useState<Record<string, unknown>>(
    initialDraft?.valuationAnswers ?? {},
  );
  const [valuationQuestionSnapshot, setValuationQuestionSnapshot] = useState<Record<string, unknown>>(
    initialDraft?.valuationAnswers ?? {},
  );
  const [valuationReviewAnswers, setValuationReviewAnswers] = useState<Record<string, unknown>>(
    initialDraft?.valuationReviewAnswers ?? {},
  );
  const [financingBasis, setFinancingBasis] = useState(
    String(initialDraft?.valuationReviewAnswers?.finance_basis ?? "all_equity"),
  );
  const [financingDetailsOpen, setFinancingDetailsOpen] = useState(
    initialDraft?.valuationReviewAnswers?.finance_basis === "market_value_financed",
  );
  const [useReviewedWorkingCapital, setUseReviewedWorkingCapital] = useState(
    Boolean(reportReadiness?.working_capital_review_required)
      || initialDraft?.valuationReviewAnswers?.wc_basis === "adviser_estimate",
  );
  const [workingCapitalDetailsOpen, setWorkingCapitalDetailsOpen] = useState(
    initialDraft?.valuationReviewAnswers?.wc_basis === "adviser_estimate" || Boolean(reportReadiness?.working_capital_review_required),
  );
  const [creditStage, setCreditStage] = useState<CreditStage>(initialDraft?.creditStage ?? "research-hints");
  const [creditAnswers, setCreditAnswers] = useState<Record<string, unknown>>(
    initialDraft?.creditAnswers ?? {},
  );
  const [creditRepaymentProfile, setCreditRepaymentProfile] = useState(
    String(initialDraft?.creditAnswers?.repayment_profile ?? ""),
  );
  const [creditInterestOnlyPeriodYears, setCreditInterestOnlyPeriodYears] = useState(
    String(initialDraft?.creditAnswers?.interest_only_period_years ?? ""),
  );
  const [creditCovenantPackageLevel, setCreditCovenantPackageLevel] = useState<string>(
    normaliseCreditCovenantPackageLevel(initialDraft?.creditAnswers?.covenant_package_level),
  );
  const [selectedCreditCovenants, setSelectedCreditCovenants] = useState<string[]>(
    selectedCreditCovenantsFromDraft(initialDraft?.creditAnswers ?? {}),
  );
  const [error, setError] = useState("");
  const [industryCheck, setIndustryCheck] = useState<{
    status: string; message: string; industry?: string; source_date?: string;
    total_unlevered_beta?: number; geography?: string; source_firm_count?: number; source_cell?: string;
  } | null>(null);
  const [industryChecking, setIndustryChecking] = useState(false);
  const industryCheckSequence = useRef(0);
  const answeredRequiredValuationAnswers = valuationRequiredAnswers.filter(({ name }) =>
    String(valuationQuestionSnapshot[name] ?? valuationAnswers[name] ?? "").trim(),
  ).length;
  const optionalValuationAnswers = valuationOptionalSummary
    .map(([name, label]) => ({
      name,
      label,
      value: valuationOptionalAnswerText(name, valuationAnswers[name]),
    }))
    .filter((item) => item.value);
  const optionalCreditAnswers = creditAnswerSummary
    .map(([name, label]) => ({
      name,
      label,
      value: creditOptionalAnswerText(name, creditAnswers[name]),
    }))
    .filter((item) => item.value);

  useEffect(() => {
    if (reportType !== "valuation_advisory") return;
    let cancelled = false;
    apiFetch<ValuationIndustries>("/wizard/valuation-industries")
      .then((catalogue) => {
        if (!cancelled) {
          setValuationIndustries(catalogue);
          setValuationIndustriesError("");
        }
      })
      .catch(() => {
        if (!cancelled) setValuationIndustriesError("The published industry list could not be loaded. You can leave this optional choice blank or retry.");
      });
    return () => { cancelled = true; };
  }, [reportType, industryRequest]);

  useEffect(() => {
    let cancelled = false;

    apiFetch<ProfileStatus>(`/wizard/company/${companyId}/profile-status`)
      .then((status) => {
        if (!cancelled) setProfileStatus(status);
      })
      .catch(() => {
        if (!cancelled) setProfileStatus(null);
      });

    return () => {
      cancelled = true;
    };
  }, [companyId]);

  useEffect(() => {
    let cancelled = false;
    if (reportType !== "valuation_advisory") return;
    if (initialDraft?.normalisations !== undefined) return;

    apiFetch<EbitdaAdjustment[]>(`/wizard/company/${companyId}/ebitda-adjustments`)
      .then((rows) => {
        if (cancelled) return;
        setNormalisations(
          rows.map((row) => ({
            id: String(row.id),
            label: row.label ?? "",
            amount: String(row.amount ?? ""),
            rationale: row.rationale ?? "",
          })),
        );
      })
      .catch(() => {
        if (!cancelled) setNormalisations([]);
      });

    return () => {
      cancelled = true;
    };
  }, [companyId, initialDraft?.normalisations, reportType]);

  function visibleFormAnswers({ includeEmpty = false }: { includeEmpty?: boolean } = {}): Record<string, unknown> {
    const form = formRef.current;
    if (!form) return {};
    const answers = answersFromFormData(new FormData(form), { includeEmpty });
    const noPublicSourceChoice = form.querySelector<HTMLInputElement>('input[name="public_source_unavailable"]');
    if (noPublicSourceChoice) answers.public_source_unavailable = noPublicSourceChoice.checked;
    const financingConfirmation = form.querySelector<HTMLInputElement>('input[name="finance_confirmed"]');
    if (financingConfirmation) answers.finance_confirmed = financingConfirmation.checked;
    const workingCapitalConfirmation = form.querySelector<HTMLInputElement>('input[name="wc_confirmed"]');
    if (workingCapitalConfirmation) answers.wc_confirmed = workingCapitalConfirmation.checked;
    return answers;
  }

  function persistDraft(nextDraft: IntakeDraft) {
    onDraftChange?.(nextDraft);
  }

  function invalidateIndustryCheck() {
    industryCheckSequence.current += 1;
    setIndustryCheck(null);
    setIndustryChecking(false);
  }

  async function checkValuationIndustry() {
    const sequence = ++industryCheckSequence.current;
    const answers = { ...valuationAnswers, ...visibleFormAnswers({ includeEmpty: true }) };
    setIndustryChecking(true);
    setIndustryCheck(null);
    try {
      const result = await postJson<NonNullable<typeof industryCheck>>(
        `/wizard/company/${companyId}/valuation-industry-check`,
        { industry: String(answers.damodaran_industry ?? ""), operations: String(answers.operations_and_services ?? ""),
          valuation_date: String(answers.valuation_date ?? "") || null },
      );
      if (sequence === industryCheckSequence.current) setIndustryCheck(result);
    } catch {
      if (sequence === industryCheckSequence.current) setIndustryCheck({ status: "error", message: "The industry check is unavailable. Please try again." });
    } finally {
      if (sequence === industryCheckSequence.current) setIndustryChecking(false);
    }
  }

  function saveVisibleDraft() {
    const visible = visibleFormAnswers({ includeEmpty: true });
    if (reportType === "bank_credit_paper") {
      persistDraft({ creditStage, creditAnswers: { ...creditAnswers, ...visible } });
    } else if (reportType === "valuation_advisory") {
      const currentRows = [...(formRef.current?.querySelectorAll<HTMLDivElement>(".normalisation-row") ?? [])].map((element, index) => {
        const inputs = element.querySelectorAll("input");
        return { id: normalisations[index].id, label: inputs[0].value, amount: inputs[1].value, rationale: inputs[2].value };
      });
      persistDraft({ valuationStage,
        valuationAnswers: valuationStage === "questions" ? { ...valuationAnswers, ...visible } : valuationAnswers,
        valuationReviewAnswers: valuationStage === "earnings-review" ? { ...valuationReviewAnswers, ...visible } : valuationReviewAnswers,
        normalisations: valuationStage === "earnings-review" ? currentRows : normalisations,
      });
    }
  }

  function addNormalisation() {
    const rows = [
      ...normalisations,
      { id: `new-${Date.now()}`, label: "", amount: "", rationale: "" },
    ];
    setNormalisations(rows);
    persistDraft({ ...initialDraft, normalisations: rows });
  }

  function addProfileNormalisation(row: NormalisationRow) {
    if (normalisations.length >= 50 || normalisations.some((item) => item.id === row.id)) return;
    const rows = [...normalisations, row];
    setNormalisations(rows);
    persistDraft({ ...initialDraft, normalisations: rows });
  }

  function updateNormalisation(id: string, key: keyof NormalisationRow, value: string) {
    setNormalisations((rows) => rows.map((row) => (row.id === id ? { ...row, [key]: value } : row)));
  }

  function removeNormalisation(id: string) {
    const rows = normalisations.filter((row) => row.id !== id);
    setNormalisations(rows);
    persistDraft({ ...initialDraft, normalisations: rows });
  }

  function updateValuationQuestionSnapshot(name: string, value: string) {
    setValuationQuestionSnapshot((current) => ({ ...current, [name]: value }));
  }

  function updateCreditCovenantPackage(level: string) {
    const nextLevel = normaliseCreditCovenantPackageLevel(level);
    const nextCovenants = [...creditCovenantPackageDefaults[nextLevel]];
    setCreditCovenantPackageLevel(nextLevel);
    setSelectedCreditCovenants(nextCovenants);
    persistDraft({ creditStage, creditAnswers: { ...creditAnswers, ...visibleFormAnswers({ includeEmpty: true }),
      covenant_package_level: nextLevel, selected_covenants: nextCovenants } });
  }

  function toggleCreditCovenant(value: string, checked: boolean) {
    setSelectedCreditCovenants((current) => {
      if (checked) {
        return current.includes(value) ? current : [...current, value];
      }
      return current.filter((item) => item !== value);
    });
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    const formData = new FormData(event.currentTarget);
    const visibleAnswers = answersFromFormData(formData, { includeEmpty: reportType === "valuation_advisory" });
    const noPublicSourceChoice = event.currentTarget.querySelector<HTMLInputElement>('input[name="public_source_unavailable"]');
    if (noPublicSourceChoice) visibleAnswers.public_source_unavailable = noPublicSourceChoice.checked;
    const financingConfirmation = event.currentTarget.querySelector<HTMLInputElement>('input[name="finance_confirmed"]');
    if (financingConfirmation) visibleAnswers.finance_confirmed = financingConfirmation.checked;
    const workingCapitalConfirmation = event.currentTarget.querySelector<HTMLInputElement>('input[name="wc_confirmed"]');
    if (workingCapitalConfirmation) visibleAnswers.wc_confirmed = workingCapitalConfirmation.checked;

    if (reportType === "valuation_advisory") {
      let answers = { ...valuationAnswers, ...valuationReviewAnswers, ...visibleAnswers };
      const missingAnswer = valuationRequiredAnswers.find(({ name }) => !answers[name]);
      if (missingAnswer) {
        setError(`Please tell us ${missingAnswer.missingLabel}.`);
        return;
      }

      if (
        valuationStage === "earnings-review"
        && reportReadiness?.requires_debt_confirmation
        && String(answers.debt_override ?? "").trim() === ""
      ) {
        setError("Confirm interest-bearing debt at the valuation date, or enter 0 if the business has no borrowings.");
        return;
      }
      if (
        valuationStage === "earnings-review"
        && reportReadiness?.requires_cash_confirmation
        && String(answers.cash_override ?? "").trim() === ""
      ) {
        setError("Confirm cash at the valuation date, or enter 0 if the business has no cash balance.");
        return;
      }

      const sourceHintResult = normaliseValuationSourceHints(answers);
      if (sourceHintResult.error) {
        setError(sourceHintResult.error);
        return;
      }
      answers = sourceHintResult.answers;

      const selectedIndustry = String(answers.damodaran_industry ?? "");
      if (selectedIndustry && !valuationIndustries?.industries.includes(selectedIndustry)) {
        setError("Choose a valuation industry from the published list, or leave it blank to use business evidence.");
        return;
      }

      if (valuationStage === "questions") {
        if (publicSourceChoiceRequired && !String(answers.company_website ?? "").trim()
          && !(Array.isArray(answers.public_source_urls) && answers.public_source_urls.length)
          && answers.public_source_unavailable !== true) {
          setError("Add a public business link, or confirm that none is available. The report will state when company background could not be independently verified.");
          return;
        }
        setValuationAnswers(answers);
        setValuationQuestionSnapshot(answers);
        persistDraft({
          valuationStage: "earnings-review",
          valuationAnswers: answers,
          valuationReviewAnswers,
          normalisations,
        });
        setValuationStage("earnings-review");
        window.scrollTo({ top: 0, behavior: "instant" });
        return;
      }

      for (const [field, label] of valuationOptionalMoneyOverrides) {
        const value = answers[field];
        if (value === undefined || value === "") continue;
        const numberValue = Number(value);
        if (!Number.isFinite(numberValue)) {
          setError(`${label} must be a number.`);
          return;
        }
        if (numberValue < 0) {
          setError(`${label} must be zero or greater.`);
          return;
        }
      }
      if (answers.owner_remuneration_replaced !== undefined && answers.owner_remuneration_replaced !== ""
          && (answers.replacement_manager_cost === undefined || answers.replacement_manager_cost === "")) {
        setError("Enter the annual replacement manager cost when providing owner remuneration to replace.");
        return;
      }

      const customGrowth = answers.custom_growth_rate;
      if (
        customGrowth !== undefined
        && customGrowth !== ""
        && (!Number.isFinite(Number(customGrowth)) || Number(customGrowth) < -50 || Number(customGrowth) > 100)
      ) {
        setError("The optional supported revenue-growth view must be between -50 and 100.");
        return;
      }
      if (reportReadiness?.working_capital_review_required && answers.wc_basis !== "adviser_estimate") {
        setError("Provide a documented forecast operating working-capital ratio before preparing the valuation.");
        return;
      }
      if (answers.wc_basis === "adviser_estimate") {
        const rawRatio = answers.wc_ratio_pct;
        const ratio = Number(rawRatio);
        const source = String(answers.wc_source ?? "").trim();
        const asOf = String(answers.wc_as_of ?? "");
        if (rawRatio == null || String(rawRatio).trim() === "" || !Number.isFinite(ratio) || ratio < -100 || ratio > 100) {
          setError("Enter forecast operating working capital between -100% and 100% of revenue.");
          return;
        }
        if (Math.round(ratio * 100) / 100 !== ratio) {
          setError("Enter the working-capital percentage to no more than two decimal places.");
          return;
        }
        if (source.length < 12 || !asOf || answers.wc_confirmed !== true) {
          setError("Add the working-capital source and date, and confirm that cash and interest-bearing debt are excluded.");
          return;
        }
        if (answers.valuation_date && asOf > String(answers.valuation_date)) {
          setError("The working-capital source date cannot be after the valuation date.");
          return;
        }
        answers.valuation_working_capital = { ratio_pct: ratio, source, as_of: asOf, confirmed: true };
      } else {
        delete answers.valuation_working_capital;
      }
      for (const key of Object.keys(answers)) if (key.startsWith("wc_")) delete answers[key];
      const basis = String(answers.finance_basis ?? "all_equity");
      if (basis === "market_value_financed") {
        const target = Number(answers.finance_target_de_pct);
        const debtCost = Number(answers.finance_cost_of_debt_pct);
        const tax = Number(answers.finance_tax_pct);
        const source = String(answers.finance_source ?? "").trim();
        const sourceDate = String(answers.finance_as_of ?? "");
        if (!Number.isFinite(target) || target <= 0 || target > 1000 ||
          !Number.isFinite(debtCost) || debtCost <= 0 || debtCost > 100 ||
          answers.finance_tax_pct === "" || answers.finance_tax_pct == null ||
          !Number.isFinite(tax) || tax < 0 || tax > 99) {
          setError("Enter a positive target debt/equity percentage up to 1,000%, a debt cost up to 100%, and a tax rate from 0% to 99%.");
          return;
        }
        if (source.length < 12 || !sourceDate || answers.finance_confirmed !== true) {
          setError("Add the financing source and date, and confirm the market-value and debt-cost basis.");
          return;
        }
        if (answers.valuation_date && sourceDate > String(answers.valuation_date)) {
          setError("The financing source date cannot be after the valuation date.");
          return;
        }
        answers.valuation_financing = {
          basis, target_de_pct: target, cost_of_debt_pct: debtCost, tax_pct: tax,
          source, as_of: sourceDate, confirmed: true,
        };
      } else {
        answers.valuation_financing = { basis: "all_equity" };
      }
      for (const key of Object.keys(answers)) if (key.startsWith("finance_")) delete answers[key];
      const completedNormalisations = normalisations.filter(
        (row) => row.label.trim() || row.amount.trim() || row.rationale.trim(),
      );
      for (const [index, row] of completedNormalisations.entries()) {
        const label = row.label.trim();
        const amountText = row.amount.trim();
        const amount = Number(amountText);
        const rationale = row.rationale.trim();
        if (!label) {
          setError(`Adjustment ${index + 1} needs a label, or remove the row.`);
          return;
        }
        if (!amountText || !Number.isFinite(amount) || amount === 0) {
          setError(`Adjustment ${index + 1} needs a non-zero amount, or remove the row.`);
          return;
        }
        if (!rationale) {
          setError(`Adjustment ${index + 1} needs a short rationale, or remove the row.`);
          return;
        }
      }
      answers.normalisations = completedNormalisations.map((row) => ({
        label: row.label.trim(),
        amount: Number(row.amount),
        rationale: row.rationale.trim(),
      }));
      persistDraft({
        valuationStage,
        valuationAnswers,
        valuationReviewAnswers: { ...valuationReviewAnswers, ...visibleAnswers },
        normalisations,
      });
      onSubmit(answers);
      return;
    }

    if (reportType === "bank_credit_paper") {
      let answers = { ...creditAnswers, ...visibleAnswers };
      const sourceHintResult = normaliseCreditSourceHints(answers);
      if (sourceHintResult.error) {
        setError(sourceHintResult.error);
        return;
      }
      answers = sourceHintResult.answers;

      if (creditStage === "research-hints") {
        const hasApprovedSource = Boolean(
          String(answers.company_website ?? "").trim()
          || (Array.isArray(answers.public_source_urls) && answers.public_source_urls.length),
        );
        if (publicSourceChoiceRequired && !hasApprovedSource && answers.public_source_unavailable !== true) {
          setError("Add a public business link, or confirm that none is available. The report will state when company background could not be independently verified.");
          return;
        }
        setCreditAnswers(answers);
        persistDraft({
          creditStage: "facility-questions",
          creditAnswers: answers,
        });
        setCreditStage("facility-questions");
        window.scrollTo({ top: 0, behavior: "instant" });
        return;
      }

      const missingAnswer = creditRequiredAnswers.find(({ name }) => !String(answers[name] ?? "").trim());
      if (missingAnswer) {
        setError(`Please tell us ${missingAnswer.missingLabel}.`);
        return;
      }

      const numericFields = [
        ["amount_requested", "Facility amount"],
        ["proposed_term_years", "Term of debt"],
        ["conservative_funding_cost_pct", "Conservative funding cost"],
        ["lvr_percent", "LVR / advance rate"],
      ] as const;
      for (const [field, label] of numericFields) {
        const numberValue = Number(answers[field]);
        if (!Number.isFinite(numberValue) || numberValue <= 0) {
          setError(`${label} must be greater than zero.`);
          return;
        }
        if (field === "proposed_term_years" && (numberValue < 0.25 || numberValue > 30)) {
          setError("Term of debt must be between 0.25 and 30 years.");
          return;
        }
        if (field === "conservative_funding_cost_pct" && numberValue > 30) {
          setError("Conservative funding cost must be 30% or less.");
          return;
        }
        if (field === "lvr_percent" && numberValue > 100) {
          setError("LVR / advance rate must be 100% or less.");
          return;
        }
        answers[field] = numberValue;
      }

      const optionalNumericFields = [
        ["transaction_value", "Purchase price / asset value"],
        ["purchase_consideration", "Purchase consideration payable"],
        ["equity_contribution", "Equity contribution"],
        ["refinance_amount", "Refinance amount"],
        ["transaction_costs", "Transaction costs"],
        ["working_capital_buffer", "Working-capital buffer"],
        ["sponsor_bridge_amount", "Additional bridge amount"],
        ["sponsor_bridge_term_months", "Bridge term"],
      ] as const;
      for (const [field, label] of optionalNumericFields) {
        const value = answers[field];
        if (value === undefined || value === "") continue;
        const numberValue = Number(value);
        const allowsZero = ["purchase_consideration", "equity_contribution", "refinance_amount",
          "transaction_costs", "working_capital_buffer", "sponsor_bridge_amount"].includes(field);
        if (!Number.isFinite(numberValue) || numberValue < 0 || (!allowsZero && numberValue === 0)) {
          setError(`${label} must be ${allowsZero ? "zero or greater" : "greater than zero"}, or left blank.`);
          return;
        }
        if (field === "sponsor_bridge_term_months" && numberValue > 60) {
          setError("Bridge term must be 60 months or less.");
          return;
        }
        answers[field] = numberValue;
      }

      const securityValue = answers.security_value;
      if (securityValue !== undefined && securityValue !== "") {
        const numberValue = Number(securityValue);
        if (!Number.isFinite(numberValue) || numberValue <= 0) {
          setError("Security value must be greater than zero, or left blank.");
          return;
        }
        answers.security_value = numberValue;
      }

      if (!creditSecurityLabels[String(answers.security_package)]) {
        setError("Please choose what security is available.");
        return;
      }
      if (!creditRepaymentProfileLabels[String(answers.repayment_profile)]) {
        setError("Please choose the repayment profile.");
        return;
      }
      if (answers.repayment_profile === "interest_only_then_amortising") {
        const termYears = Number(answers.proposed_term_years);
        const interestOnlyYears = Number(answers.interest_only_period_years);
        if (!Number.isInteger(termYears) || termYears < 2) {
          setError("A staged repayment term must be a whole number of at least 2 years.");
          return;
        }
        if (!Number.isInteger(interestOnlyYears) || interestOnlyYears < 1) {
          setError("Enter the interest-only period as a whole number of years.");
          return;
        }
        if (interestOnlyYears >= termYears) {
          setError("The interest-only period must be shorter than the facility term.");
          return;
        }
        answers.interest_only_period_years = interestOnlyYears;
      } else {
        delete answers.interest_only_period_years;
      }
      if (!selectedCreditCovenants.length) {
        setError("Please choose at least one covenant or lender control.");
        return;
      }
      answers.covenant_package_level = creditCovenantPackageLevel;
      answers.selected_covenants = selectedCreditCovenants;

      const privateCreditContext = normaliseOptionalText(
        answers.private_credit_context,
        "Credit context",
        1200,
      );
      if (privateCreditContext.error) {
        setError(privateCreditContext.error);
        return;
      }
      answers.private_credit_context = privateCreditContext.text;

      const securityNotes = normaliseOptionalText(answers.security_notes, "Security notes", 600);
      if (securityNotes.error) {
        setError(securityNotes.error);
        return;
      }
      answers.security_notes = securityNotes.text;

      const sourceOfRepayment = normaliseOptionalText(answers.source_of_repayment, "Source of repayment", 500);
      if (sourceOfRepayment.error) {
        setError(sourceOfRepayment.error);
        return;
      }
      answers.source_of_repayment = sourceOfRepayment.text;

      const bridgeRepaymentSource = normaliseOptionalText(
        answers.sponsor_bridge_repayment_source,
        "Bridge repayment source",
        500,
      );
      if (bridgeRepaymentSource.error) {
        setError(bridgeRepaymentSource.error);
        return;
      }
      answers.sponsor_bridge_repayment_source = bridgeRepaymentSource.text;

      persistDraft({
        creditStage,
        creditAnswers: answers,
      });
      onSubmit(answers);
      return;
    }

    setError("This report type is not available in the self-serve wizard right now.");
  }

  function goBack() {
    setError("");
    if (reportType === "valuation_advisory" && valuationStage === "earnings-review") {
      const nextReviewAnswers = { ...valuationReviewAnswers, ...visibleFormAnswers({ includeEmpty: true }) };
      setValuationReviewAnswers(nextReviewAnswers);
      persistDraft({
        valuationStage: "questions",
        valuationAnswers,
        valuationReviewAnswers: nextReviewAnswers,
        normalisations,
      });
      setValuationStage("questions");
      window.scrollTo({ top: 0, behavior: "instant" });
      return;
    }
    if (reportType === "valuation_advisory") {
      persistDraft({
        valuationStage: "questions",
        valuationAnswers: { ...valuationAnswers, ...visibleFormAnswers({ includeEmpty: true }) },
        valuationReviewAnswers,
        normalisations,
      });
    }
    if (reportType === "bank_credit_paper" && creditStage === "facility-questions") {
      const nextCreditAnswers = { ...creditAnswers, ...visibleFormAnswers({ includeEmpty: true }) };
      setCreditAnswers(nextCreditAnswers);
      persistDraft({
        creditStage: "research-hints",
        creditAnswers: nextCreditAnswers,
      });
      setCreditStage("research-hints");
      window.scrollTo({ top: 0, behavior: "instant" });
      return;
    }
    if (reportType === "bank_credit_paper") {
      persistDraft({
        creditStage: "research-hints",
        creditAnswers: { ...creditAnswers, ...visibleFormAnswers({ includeEmpty: true }) },
      });
    }
    onBack();
  }

  if (reportType === "bank_credit_paper") {
    return (
      <form ref={formRef} className="wizard-form" onSubmit={submit} onChange={saveVisibleDraft} noValidate>
        {error ? (
          <div role="alert" className="alert alert-error">
            {error}
          </div>
        ) : null}
        {profileStatus && profileStatus.sections_complete < profileStatus.total ? (
          <div className="alert alert-info">
            {demoMode
              ? "Demo mode will add sample business and sector context. You only need to complete the lender questions below."
              : "You can continue. AccountIQ will research the business and sector using public sources. Your uploaded accounts supply the financial analysis; the remaining questions cover lender-specific facts."}
          </div>
        ) : null}
        <IntakeEvidencePanel
          reportType={reportType}
          readiness={reportReadiness}
          onAddDocuments={onAddDocuments}
        />

        <div className="valuation-intake-progress" aria-label="Credit paper progress">
          <div>
            <span className="eyebrow">Credit paper details</span>
            <strong>
              {creditStage === "research-hints" ? "Client research setup" : "Facility and security questions"}
            </strong>
          </div>
          <span>
            {creditStage === "research-hints" ? "Step 1 of 2" : "Step 2 of 2"}
          </span>
        </div>

        {creditStage === "research-hints" ? (
          <>
            <section className="valuation-question-contract" aria-labelledby="credit-research-contract-title">
              <div>
                <span className="eyebrow">Research first</span>
                <h2 id="credit-research-contract-title">AccountIQ will research the client before drafting</h2>
              </div>
              <p>
                The uploaded accounts provide the numbers. AccountIQ can collect public company context from
                the website and links you approve. Add a public link, or confirm that none is available; without
                a link, the report will say that company background was not independently verified. After the facility details, a tailored follow-up
                checks current trading, key risks, existing debts and repayment evidence. You can mark anything
                unknown; the report will list the information still needed.
              </p>
              <ul>
                <li>Uploaded financials drive the credit metrics and balance-sheet strength view</li>
                <li>Public sources support the borrower and industry sections</li>
                <li>The next screen asks for facility, LVR, funding cost and security details; tailored report questions follow</li>
              </ul>
            </section>

            <fieldset>
              <legend>{publicSourceChoiceRequired ? "Public-source scope" : "Optional public-source hints"}</legend>
              <label htmlFor="credit-company-website">
                Business website or public link <span className="optional-label">Optional</span>
                <input
                  id="credit-company-website"
                  name="company_website"
                  type="url"
                  placeholder="https://example.co.nz"
                  defaultValue={String(creditAnswers.company_website ?? "")}
                />
                <span className="field-help">Recommended for evidence-mode research. AccountIQ can read this site and a small number of relevant pages on the same domain.</span>
              </label>
              {publicSourceChoiceRequired ? (
                <label className="public-source-unavailable-choice">
                  <input
                    type="checkbox"
                    name="public_source_unavailable"
                    value="true"
                    defaultChecked={creditAnswers.public_source_unavailable === true || creditAnswers.public_source_unavailable === "true"}
                  />
                  I don&apos;t have a public website or other business link to share.
                  <span className="field-help">Continue with the uploaded accounts and my answers. The report will state that company background could not be independently verified.</span>
                </label>
              ) : null}
              <details className="optional-research-details">
                <summary>Optional: add location, ownership or other public links</summary>
                <p>Leave these blank if you do not have them handy. The uploaded financials remain the source for the credit calculations.</p>
                <div className="valuation-question-grid">
                  <label htmlFor="credit-company-location">
                    Main location
                    <input
                      id="credit-company-location"
                      name="company_location"
                      placeholder="e.g. Henderson, Auckland"
                      defaultValue={String(creditAnswers.company_location ?? "")}
                    />
                    <span className="field-help">Useful for local competitors, branch network and sector context.</span>
                  </label>
                  <label htmlFor="credit-borrower-structure">
                    Borrower / ownership structure
                    <input
                      id="credit-borrower-structure"
                      name="borrower_structure"
                      placeholder="e.g. HoldCo borrower; operating company; owner support"
                      defaultValue={String(creditAnswers.borrower_structure ?? "")}
                    />
                    <span className="field-help">Add anything the accounts and public research may not show.</span>
                  </label>
                  <label htmlFor="credit-public-source-urls" className="valuation-wide-field">
                    Helpful public links
                    <textarea
                      id="credit-public-source-urls"
                      name="public_source_urls"
                      rows={3}
                      placeholder="Companies Office profile, LinkedIn, media article or industry page"
                      defaultValue={
                        Array.isArray(creditAnswers.public_source_urls)
                          ? creditAnswers.public_source_urls.join("\n")
                          : String(creditAnswers.public_source_urls ?? "")
                      }
                    />
                    <span className="field-help">Add one or more public URLs if there is no official site. AccountIQ records what it retrieved and does not use unreadable pages for factual claims.</span>
                  </label>
                  <ProfileContextPicker companyId={companyId} value={String(creditAnswers.reviewed_business_profile ?? "")}
                    onChange={(value) => setCreditAnswers((current) => ({ ...current, reviewed_business_profile: value }))} />
                </div>
              </details>
            </fieldset>

            <section className="valuation-next-step-note" aria-labelledby="credit-next-step-title">
              <div>
                <span className="eyebrow">Next</span>
                <h3 id="credit-next-step-title">A short lender input set</h3>
              </div>
              <p>
                The next screen asks for the items that change the credit view: facility amount,
                LVR, conservative funding cost, debt term and available security.
              </p>
            </section>
          </>
        ) : (
          <>
            {optionalCreditAnswers.length ? (
              <section className="valuation-answer-summary" aria-labelledby="credit-research-summary-title">
                <div className="valuation-answer-summary-header">
                  <div>
                    <span className="eyebrow">Research setup</span>
                    <h3 id="credit-research-summary-title">Client research hints retained</h3>
                  </div>
                </div>
                <dl>
                  {optionalCreditAnswers.map(({ name, label, value }) => (
                    <div key={name}>
                      <dt>{label}</dt>
                      <dd>{value}</dd>
                    </div>
                  ))}
                </dl>
              </section>
            ) : null}

            <section className="valuation-question-contract" aria-labelledby="credit-facility-contract-title">
              <div>
                <span className="eyebrow">Lender questions</span>
                <h2 id="credit-facility-contract-title">Tell us about the borrowing you have in mind</h2>
              </div>
              <p>
                We use your accounts to assess whether earnings could cover the repayments.
                Tell us how much you need, why you need it, and any terms discussed with a lender.
                If you are testing a scenario, say so in the notes; the report will not treat it as a loan approval.
              </p>
              <ul>
                {creditRequiredAnswers.map(({ name, label }) => (
                  <li key={name}>{label}</li>
                ))}
              </ul>
            </section>

            <fieldset>
              <legend>Facility request</legend>
              <div className="valuation-question-grid">
                <label htmlFor="credit-loan-purpose" className="valuation-wide-field">
                  What is the debt for? <span className="required" aria-hidden="true">*</span>
                  <textarea
                    id="credit-loan-purpose"
                    name="loan_purpose"
                    rows={3}
                    placeholder="e.g. acquisition funding, working capital, refinance, fleet purchase, property-backed facility"
                    defaultValue={String(creditAnswers.loan_purpose ?? "")}
                  />
                </label>
                <label htmlFor="credit-amount-requested">
                  Facility amount requested ($) <span className="required" aria-hidden="true">*</span>
                  <input
                    id="credit-amount-requested"
                    name="amount_requested"
                    type="number"
                    min="0"
                    step="1000"
                    defaultValue={String(creditAnswers.amount_requested ?? "")}
                  />
                </label>
                <label htmlFor="credit-term">
                  Term of debt (years) <span className="required" aria-hidden="true">*</span>
                  <input
                    id="credit-term"
                    name="proposed_term_years"
                    type="number"
                    min="0.25"
                    max="30"
                    step="0.25"
                    defaultValue={String(creditAnswers.proposed_term_years ?? "")}
                  />
                  <span className="field-hint">Use quarters of a year for shorter facilities, such as 0.25 for three months. The paper shows annualised coverage and prorates interest for partial years.</span>
                </label>
                <label htmlFor="credit-funding-cost">
                  Conservative funding cost (%) <span className="required" aria-hidden="true">*</span>
                  <input
                    id="credit-funding-cost"
                    name="conservative_funding_cost_pct"
                    type="number"
                    min="0"
                    max="30"
                    step="0.05"
                    placeholder="e.g. 8.50"
                    defaultValue={String(creditAnswers.conservative_funding_cost_pct ?? "")}
                  />
                  <span className="field-help">The annual interest rate plus ongoing finance costs. Use terms supplied by your lender, or clearly describe an illustrative rate in the notes. This is an input to the repayment calculation, not a rate offered by AccountIQ.</span>
                </label>
                <label htmlFor="credit-repayment-profile">
                  Repayment profile <span className="required" aria-hidden="true">*</span>
                  <select
                    id="credit-repayment-profile"
                    name="repayment_profile"
                    defaultValue={String(creditAnswers.repayment_profile ?? "")}
                    onChange={(event) => setCreditRepaymentProfile(event.target.value)}
                  >
                    <option value="">Select...</option>
                    {Object.entries(creditRepaymentProfileLabels).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
                {creditRepaymentProfile === "interest_only_then_amortising" && (
                  <label htmlFor="credit-interest-only-period">
                    Interest-only period (whole years) <span className="required" aria-hidden="true">*</span>
                    <input
                      id="credit-interest-only-period"
                      name="interest_only_period_years"
                      type="number"
                      min="1"
                      max="29"
                      step="1"
                      value={creditInterestOnlyPeriodYears}
                      onChange={(event) => setCreditInterestOnlyPeriodYears(event.target.value)}
                    />
                    <span className="field-help">No principal is scheduled during these years. The remaining balance is repaid evenly over the rest of the facility term.</span>
                  </label>
                )}
              </div>
            </fieldset>

            <fieldset>
              <legend>Security and LVR</legend>
              <div className="valuation-question-grid">
                <label htmlFor="credit-security-package">
                  Can the debt be secured? <span className="required" aria-hidden="true">*</span>
                  <select
                    id="credit-security-package"
                    name="security_package"
                    defaultValue={String(creditAnswers.security_package ?? "")}
                  >
                    <option value="">Select...</option>
                    {Object.entries(creditSecurityLabels).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
                <label htmlFor="credit-lvr">
                  LVR / advance rate (%) <span className="required" aria-hidden="true">*</span>
                  <input
                    id="credit-lvr"
                    name="lvr_percent"
                    type="number"
                    min="0"
                    max="100"
                    step="0.1"
                    placeholder="e.g. 60"
                    defaultValue={String(creditAnswers.lvr_percent ?? "")}
                  />
                  <span className="field-help">The maximum loan as a share of the security value. For example, a $150,000 loan against $200,000 of security is 75%. Use the lender’s limit, or identify this as a planning assumption in the notes.</span>
                </label>
                <label htmlFor="credit-security-value">
                  Estimated security value ($)
                  <input
                    id="credit-security-value"
                    name="security_value"
                    type="number"
                    min="0"
                    step="1000"
                    placeholder="Optional; app can still show implied value from LVR"
                    defaultValue={String(creditAnswers.security_value ?? "")}
                  />
                </label>
                <label htmlFor="credit-security-notes" className="valuation-wide-field">
                  Security notes
                  <textarea
                    id="credit-security-notes"
                    name="security_notes"
                    rows={3}
                    placeholder="e.g. fleet list available, property owned separately, GSA possible, personal guarantee available"
                    defaultValue={String(creditAnswers.security_notes ?? "")}
                  />
                </label>
              </div>
            </fieldset>

            <details className="advanced-valuation-details credit-controls-details">
              <summary>Optional: customise lender controls (balanced defaults already applied)</summary>
              <p className="field-help">
                The balanced preset is submitted automatically. Open this only if the lender needs a lighter or more protective package.
              </p>
              <fieldset>
                <legend>Covenant package</legend>
                <div className="valuation-question-grid">
                  {Object.entries(creditCovenantPackageLabels).map(([value, label]) => (
                    <label key={value} htmlFor={`credit-covenant-package-${value}`}>
                      <input
                        id={`credit-covenant-package-${value}`}
                        name="covenant_package_level"
                        type="radio"
                        value={value}
                        checked={creditCovenantPackageLevel === value}
                        onChange={(event) => { event.stopPropagation(); updateCreditCovenantPackage(event.currentTarget.value); }}
                      />
                      {label}
                      <span className="field-help">{creditCovenantPackageDescriptions[value]}</span>
                    </label>
                  ))}
                </div>

                <div className="valuation-question-grid">
                  {creditCovenantOptions.map((option) => (
                    <label key={option.value} htmlFor={`credit-covenant-${option.value}`}>
                      <input
                        id={`credit-covenant-${option.value}`}
                        name="selected_covenants"
                        type="checkbox"
                        value={option.value}
                        checked={selectedCreditCovenants.includes(option.value)}
                        onChange={(event) => toggleCreditCovenant(option.value, event.currentTarget.checked)}
                      />
                      {option.label}
                      <span className="field-help">{option.help}</span>
                    </label>
                  ))}
                </div>

                <label htmlFor="credit-covenant-notes" className="valuation-wide-field">
                  Covenant notes
                  <textarea
                    id="credit-covenant-notes"
                    name="covenant_package_notes"
                    rows={3}
                    placeholder="Optional. e.g. Keep covenants light because existing leverage is low; add tighter controls until collateral values are confirmed."
                    defaultValue={String(creditAnswers.covenant_package_notes ?? "")}
                  />
                  <span className="field-help">
                    These notes will flow into the proposed covenants section as drafting context.
                  </span>
                </label>
              </fieldset>
            </details>

            <details className="advanced-valuation-details">
              <summary>Optional: add transaction structure, sources & uses or bridge details</summary>
              <div className="valuation-question-grid">
                <label htmlFor="credit-transaction-structure" className="valuation-wide-field">
                  Transaction / group structure
                  <textarea
                    id="credit-transaction-structure"
                    name="transaction_structure"
                    rows={3}
                    placeholder="e.g. new HoldCo owns two OpCos; acquisition and refinance consolidated at HoldCo; one monthly repayment"
                    defaultValue={String(creditAnswers.transaction_structure ?? "")}
                  />
                  <span className="field-help">Use this when the request involves an acquisition, group restructure or more than one legal entity.</span>
                </label>
                <label htmlFor="credit-ownership-sponsor" className="valuation-wide-field">
                  Ownership and sponsor context
                  <textarea
                    id="credit-ownership-sponsor"
                    name="ownership_and_sponsor"
                    rows={3}
                    placeholder="e.g. sponsor retains 55%; investor subscribes 45%; owner-operator remains managing director"
                    defaultValue={String(creditAnswers.ownership_and_sponsor ?? "")}
                  />
                </label>
                <label htmlFor="credit-acquisition-rationale" className="valuation-wide-field">
                  Acquisition rationale
                  <textarea
                    id="credit-acquisition-rationale"
                    name="acquisition_rationale"
                    rows={3}
                    placeholder="Contracts, strategic fit, recurring demand, synergies, market access or continuity supporting the transaction"
                    defaultValue={String(creditAnswers.acquisition_rationale ?? "")}
                  />
                </label>
                <label htmlFor="credit-refinance-context" className="valuation-wide-field">
                  Existing debt / refinance context
                  <textarea
                    id="credit-refinance-context"
                    name="refinance_context"
                    rows={3}
                    placeholder="Which existing debt is being refinanced, why, and whether facilities/security are being consolidated"
                    defaultValue={String(creditAnswers.refinance_context ?? "")}
                  />
                </label>
                <label htmlFor="credit-facility-type">
                  Facility type
                  <input
                    id="credit-facility-type"
                    name="facility_type"
                    placeholder="e.g. senior secured term loan, acquisition facility, working capital line"
                    defaultValue={String(creditAnswers.facility_type ?? "")}
                  />
                </label>
                <label htmlFor="credit-facility-structure">
                  Facility structure
                  <input
                    id="credit-facility-structure"
                    name="facility_structure"
                    placeholder="e.g. senior term facility plus separate personal bridge"
                    defaultValue={String(creditAnswers.facility_structure ?? "")}
                  />
                </label>
                <label htmlFor="credit-transaction-value">
                  Purchase price / asset value ($)
                  <input
                    id="credit-transaction-value"
                    name="transaction_value"
                    type="number"
                    min="0"
                    step="1000"
                    placeholder="Optional; used for LVR / LTV context"
                    defaultValue={String(creditAnswers.transaction_value ?? "")}
                  />
                </label>
                <label htmlFor="credit-purchase-consideration">
                  Purchase consideration payable ($)
                  <input id="credit-purchase-consideration" name="purchase_consideration" type="number"
                    min="0" step="any" placeholder="Optional"
                    defaultValue={String(creditAnswers.purchase_consideration ?? "")} />
                  <span className="field-hint">Enter the cash purchase price due at settlement, excluding separately entered costs and refinancing. Asset values used only for LVR are excluded.</span>
                </label>
                <p className="field-hint valuation-wide-field">To reconcile sources and uses, enter purchase consideration, refinancing, costs, working capital, equity and separate bridge funding. Enter 0 only for items confirmed not applicable. Blank amounts remain unknown.</p>
                <label htmlFor="credit-equity-contribution">
                  Equity contribution ($)
                  <input
                    id="credit-equity-contribution"
                    name="equity_contribution"
                    type="number"
                    min="0"
                    step="any"
                    placeholder="Optional"
                    defaultValue={String(creditAnswers.equity_contribution ?? "")}
                  />
                </label>
                <label htmlFor="credit-refinance-amount">
                  Refinance amount ($)
                  <input
                    id="credit-refinance-amount"
                    name="refinance_amount"
                    type="number"
                    min="0"
                    step="any"
                    placeholder="Optional"
                    defaultValue={String(creditAnswers.refinance_amount ?? "")}
                  />
                </label>
                <label htmlFor="credit-transaction-costs">
                  Transaction costs / fees ($)
                  <input
                    id="credit-transaction-costs"
                    name="transaction_costs"
                    type="number"
                    min="0"
                    step="any"
                    placeholder="Optional"
                    defaultValue={String(creditAnswers.transaction_costs ?? "")}
                  />
                </label>
                <label htmlFor="credit-working-capital-buffer">
                  Working-capital buffer ($)
                  <input
                    id="credit-working-capital-buffer"
                    name="working_capital_buffer"
                    type="number"
                    min="0"
                    step="any"
                    placeholder="Optional"
                    defaultValue={String(creditAnswers.working_capital_buffer ?? "")}
                  />
                </label>
                <label htmlFor="credit-source-of-repayment" className="valuation-wide-field">
                  Source of repayment
                  <textarea
                    id="credit-source-of-repayment"
                    name="source_of_repayment"
                    rows={3}
                    placeholder="e.g. operating cash flow, contract cash flows, refinance, asset sale, estate distribution, shareholder support"
                    defaultValue={String(creditAnswers.source_of_repayment ?? "")}
                  />
                </label>
                <label htmlFor="credit-security-structure" className="valuation-wide-field">
                  Security and guarantee structure
                  <textarea
                    id="credit-security-structure"
                    name="security_structure"
                    rows={3}
                    placeholder="e.g. first-ranking GSAs, cross-guarantees, share pledges, property mortgage, personal guarantee"
                    defaultValue={String(creditAnswers.security_structure ?? "")}
                  />
                </label>
                <label htmlFor="credit-sponsor-bridge-amount">
                  Additional bridge amount ($)
                  <input
                    id="credit-sponsor-bridge-amount"
                    name="sponsor_bridge_amount"
                    type="number"
                    min="0"
                    step="any"
                    placeholder="Optional"
                    defaultValue={String(creditAnswers.sponsor_bridge_amount ?? "")}
                  />
                </label>
                <label htmlFor="credit-sponsor-bridge-term">
                  Bridge term (months)
                  <input
                    id="credit-sponsor-bridge-term"
                    name="sponsor_bridge_term_months"
                    type="number"
                    min="0"
                    max="60"
                    step="1"
                    placeholder="Optional"
                    defaultValue={String(creditAnswers.sponsor_bridge_term_months ?? "")}
                  />
                </label>
                <label htmlFor="credit-sponsor-bridge-repayment" className="valuation-wide-field">
                  Bridge repayment source
                  <textarea
                    id="credit-sponsor-bridge-repayment"
                    name="sponsor_bridge_repayment_source"
                    rows={3}
                    placeholder="e.g. estate distribution, shareholder contribution, property refinance, planned asset sale"
                    defaultValue={String(creditAnswers.sponsor_bridge_repayment_source ?? "")}
                  />
                </label>
                <label htmlFor="credit-sponsor-bridge-security" className="valuation-wide-field">
                  Sponsor bridge security
                  <textarea
                    id="credit-sponsor-bridge-security"
                    name="sponsor_bridge_security"
                    rows={3}
                    placeholder="Separate borrower, guarantee, property pledge, negative pledge or other bridge security"
                    defaultValue={String(creditAnswers.sponsor_bridge_security ?? "")}
                  />
                </label>
                <label htmlFor="credit-private-context" className="valuation-wide-field">
                  Private credit context
                  <textarea
                    id="credit-private-context"
                    name="private_credit_context"
                    rows={4}
                    placeholder="Key contracts, pending acquisition, owner support, seasonal working capital, covenant concerns, recent trading changes..."
                    defaultValue={String(creditAnswers.private_credit_context ?? "")}
                  />
                </label>
                <label htmlFor="credit-minimum-dscr">
                  Minimum DSCR threshold
                  <input
                    id="credit-minimum-dscr"
                    name="minimum_dscr"
                    type="number"
                    min="0"
                    max="10"
                    step="0.05"
                    placeholder="Default 1.40x"
                    defaultValue={String(creditAnswers.minimum_dscr ?? "")}
                  />
                </label>
                <label htmlFor="credit-minimum-interest-cover">
                  Minimum EBITDA interest cover
                  <input
                    id="credit-minimum-interest-cover"
                    name="minimum_interest_cover"
                    type="number"
                    min="0"
                    max="20"
                    step="0.05"
                    placeholder="Default 3.00x"
                    defaultValue={String(creditAnswers.minimum_interest_cover ?? "")}
                  />
                </label>
                <label htmlFor="credit-max-leverage">
                  Maximum senior leverage
                  <input
                    id="credit-max-leverage"
                    name="maximum_senior_leverage"
                    type="number"
                    min="0"
                    max="20"
                    step="0.05"
                    placeholder="Default 2.50x"
                    defaultValue={String(creditAnswers.maximum_senior_leverage ?? "")}
                  />
                </label>
              </div>
            </details>
          </>
        )}

        <div className="wizard-actions">
          <button type="button" className="button button-secondary" onClick={goBack}>
            {creditStage === "research-hints" ? "Back" : "Back to research setup"}
          </button>
          <button type="submit" className="button button-primary" disabled={loading}>
            {loading
              ? "Preparing..."
              : creditStage === "research-hints"
                ? "Continue to lending questions"
                : "Continue to credit questions"}
          </button>
        </div>
      </form>
    );
  }

  if (reportType !== "valuation_advisory") {
    return (
      <form ref={formRef} className="wizard-form" onSubmit={submit}>
        {error ? (
          <div role="alert" className="alert alert-error">
            {error}
          </div>
        ) : null}
        <section className="valuation-review-intro" aria-labelledby="coming-soon-report-title">
          <span className="eyebrow">Coming soon</span>
          <h2 id="coming-soon-report-title">This report type is not part of the self-serve journey yet</h2>
          <p>
            AccountIQ self-serve is focused on Valuation Advisory first. We will not ask you to
            complete a different report questionnaire inside this valuation flow.
          </p>
        </section>
        <div className="wizard-actions">
          <button type="button" className="button button-secondary" onClick={goBack}>
            Back
          </button>
          <button type="submit" className="button button-primary" disabled>
            Coming soon
          </button>
        </div>
      </form>
    );
  }

  return (
    <form ref={formRef} className="wizard-form" onSubmit={submit} onChange={() => { invalidateIndustryCheck(); saveVisibleDraft(); }} noValidate={reportType === "valuation_advisory"}>
      {error ? (
        <div role="alert" className="alert alert-error">
          {error}
        </div>
      ) : null}
      {profileStatus && profileStatus.sections_complete < profileStatus.total ? (
        <div className={reportType === "valuation_advisory" ? "alert alert-info" : "alert alert-warning"}>
          {reportType === "valuation_advisory"
            ? demoMode
              ? "Demo mode will supply sample public business context. You only need to complete the private facts below."
              : "You can continue. AccountIQ will research missing public business context; only private facts are requested below."
            : "Some profile data is incomplete - your report may have gaps. You can still generate the report."}
        </div>
      ) : null}
      <IntakeEvidencePanel
        reportType={reportType}
        readiness={reportReadiness}
        onAddDocuments={onAddDocuments}
      />

      {(
        <>
          <div className="valuation-intake-progress" aria-label="Valuation details progress">
            <div>
              <span className="eyebrow">Valuation details</span>
              <strong>
                {valuationStage === "questions" ? "Five quick answers" : "Earnings review"}
              </strong>
            </div>
            <span>
              {valuationStage === "questions"
                ? `${answeredRequiredValuationAnswers} of 5`
                : "2 of 2"}
            </span>
          </div>

          {valuationStage === "questions" ? (
            <>
          <section className="valuation-question-contract" aria-labelledby="valuation-question-contract-title">
            <div>
              <span className="eyebrow">Short by design</span>
              <h2 id="valuation-question-contract-title">Start with five private answers</h2>
              <p>
                {publicSourceChoiceRequired
                  ? "A public business link can support company background. If none is available, confirm that below and continue; the report will disclose that company background could not be independently verified. After these five answers and a quick earnings check, AccountIQ asks tailored follow-ups about details the accounts cannot establish."
                  : "Optional links and private context can be skipped. After these five answers and a quick earnings check, AccountIQ asks tailored follow-ups about details the accounts cannot establish."}
              </p>
            </div>
            <ul aria-label="Valuation intake promise">
              <li>
                <strong>5 required</strong>
                <span>Private facts only you know</span>
              </li>
              <li>
                <strong>{publicSourceChoiceRequired ? "Optional link" : "Optional clues"}</strong>
                <span>{publicSourceChoiceRequired ? "If none, confirm no public link" : "Links or context if handy"}</span>
              </li>
              <li>
                <strong>Modelled for review</strong>
                <span>Discount rate, growth and forecasts</span>
              </li>
            </ul>
          </section>

          <section
            className="valuation-required-checklist"
            aria-labelledby="valuation-required-checklist-title"
            aria-live="polite"
          >
            <div>
              <span className="eyebrow">Required answers</span>
              <h3 id="valuation-required-checklist-title">
                {answeredRequiredValuationAnswers} of 5 required answers complete
              </h3>
              <p>
                Optional research clues stay optional. This checklist only tracks the five
                private facts needed to prepare the valuation pack.
              </p>
            </div>
            <ul>
              {valuationRequiredAnswers.map(({ name, label }) => {
                const answered = Boolean(
                  String(valuationQuestionSnapshot[name] ?? valuationAnswers[name] ?? "").trim(),
                );
                return (
                  <li key={name} className={answered ? "complete" : "missing"}>
                    <span>{label}</span>
                    <strong>{answered ? "Done" : "Required"}</strong>
                  </li>
                );
              })}
            </ul>
          </section>

          <details className="optional-research-details valuation-guidance-details">
            <summary>What to do if you are not sure</summary>
            <section className="valuation-uncertainty-panel" aria-labelledby="valuation-uncertainty-title">
              <div>
                <span className="eyebrow">No guessing required</span>
                <h3 id="valuation-uncertainty-title">Not sure is an acceptable answer</h3>
                <p>
                  If you do not know an exact customer percentage, contract mix or forecast, choose
                  Not sure. AccountIQ will either use uploaded financial history or flag the item as
                  a diligence point in the report.
                </p>
              </div>
              <ul>
                <li>Use Not sure for uncertain private facts.</li>
                <li>Purpose is the only answer that needs your closest reason.</li>
                <li>No discount-rate, WACC or terminal-growth choices are required.</li>
              </ul>
            </section>
          </details>

          <details className="optional-research-details valuation-guidance-details">
            <summary>How AccountIQ prepares the report</summary>
            <section className="research-first-panel" aria-labelledby="research-first-title">
              <div>
                <span className="eyebrow">{demoMode ? "Demo journey" : "Research first"}</span>
                <h2 id="research-first-title">
                  {demoMode ? "We will simulate the desk work" : "We will do the desk work"}
                </h2>
                <p>
                  {demoMode
                    ? "AccountIQ will use sample business research, sample market evidence and simulated valuation assumptions so you can test the finished journey without an API key. You only need to answer the same private facts a live valuation would require."
                    : "AccountIQ will use the business website or public links you approve to assemble a retained evidence trail. If a live provider is configured it can broaden that research; otherwise the report labels its documented market conventions rather than presenting them as independently researched facts."}
                </p>
              </div>
              <ul>
                <li>{demoMode ? "Sample company background" : "Approved company website and public-source context"}</li>
                <li>{demoMode ? "Sample market and competitor context" : "Evidence boundaries and retained source URLs"}</li>
                <li>{demoMode ? "Sample discount-rate and inflation assumptions" : "Transparent model conventions where independent market evidence is unavailable"}</li>
                <li>{demoMode ? "Sample comparable evidence" : "Comparable evidence only when it is independently sourced"}</li>
              </ul>
              <aside className="source-trail-note" aria-label="Source trail reassurance">
                <strong>{demoMode ? "Source trail demonstrated" : "Source trail retained"}</strong>
                <span>
                  {demoMode
                    ? "The sample report demonstrates how sample public evidence and labelled demo URLs appear in the finished pack."
                    : "Public evidence and URLs are kept in the report so a reader can see what supported the company context and where documented model conventions were used."}
                </span>
              </aside>
            </section>
          </details>

          <details className="optional-research-details valuation-guidance-details">
            <summary>Why these starting answers matter</summary>
            <section className="valuation-answer-map" aria-labelledby="valuation-answer-map-title">
              <div>
                <span className="eyebrow">Why we ask</span>
                <h3 id="valuation-answer-map-title">Five starting answers, each used in the report</h3>
                <p>
                  These five answers set the starting context. Next, AccountIQ asks a short, tailored follow-up interview to fill report-specific gaps. The accounts and approved public research already supply evidence for facts they contain; private facts still need your confirmation.
                </p>
              </div>
              <dl>
                <div>
                  <dt>Purpose</dt>
                  <dd>Sets the report scope and how the conclusion is framed.</dd>
                </div>
                <div>
                  <dt>Owner or key-person dependency</dt>
                  <dd>Feeds the continuity, handover and transition-risk discussion.</dd>
                </div>
                <div>
                  <dt>Customer concentration</dt>
                  <dd>Highlights earnings risk and revenue-retention sensitivity.</dd>
                </div>
                <div>
                  <dt>Revenue predictability</dt>
                  <dd>Helps explain cash-flow reliability and recurring revenue quality.</dd>
                </div>
                <div>
                  <dt>Revenue outlook</dt>
                  <dd>Guides the growth assumption or lets us use uploaded financial history.</dd>
                </div>
              </dl>
            </section>
          </details>

          <fieldset>
            <legend>First, what is this valuation for?</legend>
            <p className="fieldset-intro">This changes how we frame the conclusion and assumptions.</p>
            <div className="valuation-question-grid">
              <label htmlFor="valuation-purpose">
                Purpose
                <select
                  id="valuation-purpose"
                  name="valuation_purpose"
                  defaultValue={String(valuationAnswers.valuation_purpose ?? "")}
                  onChange={(event) => updateValuationQuestionSnapshot("valuation_purpose", event.target.value)}
                  required
                >
                  <option value="" disabled>Select the closest reason</option>
                  <option value="understand_value">Understand what the business may be worth</option>
                  <option value="sale_or_transaction">Prepare for a sale or transaction</option>
                  <option value="shareholder_or_employee_scheme">Shareholder or employee share scheme</option>
                  <option value="succession_planning">Succession or estate planning</option>
                  <option value="finance_or_investment">Finance or investment discussions</option>
                  <option value="other">Another reason</option>
                </select>
                <span className="field-hint">
                  Used to set the report scope, reliance wording and how the valuation conclusion is framed.
                </span>
              </label>
            </div>
            <details className="optional-research-details" open={publicSourceChoiceRequired || undefined}>
              <summary>{publicSourceChoiceRequired ? "Optional: add a public link or confirm none is available" : "Optional: help us find the right business online"}</summary>
              <p>
                {publicSourceChoiceRequired
                  ? "Supplied links can support business context. Without a link, AccountIQ will not independently verify company background and will disclose this limitation in the report."
                  : "Skip this if you do not have links handy. AccountIQ will still research the business; these fields are just shortcuts for matching the correct website and public records. We use them as clues, corroborate material public facts, and keep retained source URLs in the finished report."}
              </p>
              <div className="valuation-question-grid">
                <label htmlFor="company-website">
                  Website <span className="optional-label">Optional</span>
                  <input
                    id="company-website"
                    name="company_website"
                    inputMode="url"
                    placeholder="example.co.nz or https://example.co.nz"
                    defaultValue={String(valuationAnswers.company_website ?? "")}
                  />
                  <span className="field-hint">Helps us identify the right business online.</span>
                </label>
                {publicSourceChoiceRequired ? (
                  <label className="public-source-unavailable-choice valuation-wide-field">
                    <input
                      type="checkbox"
                      name="public_source_unavailable"
                      value="true"
                      defaultChecked={valuationAnswers.public_source_unavailable === true || valuationAnswers.public_source_unavailable === "true"}
                    />
                    I don&apos;t have a public website or other business link to share.
                    <span className="field-hint">Continue with the uploaded accounts and my answers. The report will state that company background could not be independently verified.</span>
                  </label>
                ) : null}
                <label htmlFor="company-location">
                  Main location <span className="optional-label">Optional</span>
                  <input
                    id="company-location"
                    name="company_location"
                    placeholder="e.g. Auckland, New Zealand"
                    maxLength={120}
                    defaultValue={String(valuationAnswers.company_location ?? "")}
                  />
                  <span className="field-hint">
                    Helps us distinguish businesses with similar names and focus research on the right market.
                  </span>
                </label>
                <label htmlFor="public-source-urls" className="valuation-wide-field">
                  Helpful public links <span className="optional-label">Optional</span>
                  <textarea
                    id="public-source-urls"
                    name="public_source_urls"
                    rows={3}
                    placeholder="Paste any useful public links, one per line: website pages, Companies Office, LinkedIn, media articles."
                    defaultValue={
                      Array.isArray(valuationAnswers.public_source_urls)
                        ? valuationAnswers.public_source_urls.join("\n")
                        : String(valuationAnswers.public_source_urls ?? "")
                    }
                  />
                  <span className="field-hint">
                    Leave this blank if you do not have links handy.
                    Supplied links are treated as clues, not standalone proof.
                  </span>
                </label>
              </div>
            </details>
              </fieldset>

              <fieldset>
            <legend>Only you would know this</legend>
            <p className="fieldset-intro">
              Together with the purpose above, five quick answers cover the private factors that
              materially affect a valuation.
            </p>
            <div className="valuation-question-grid">
              <label htmlFor="owner-dependency">
                How dependent is the business on the owner or a key person?
                <select
                  id="owner-dependency"
                  name="owner_dependency"
                  defaultValue={String(valuationAnswers.owner_dependency ?? "")}
                  onChange={(event) => updateValuationQuestionSnapshot("owner_dependency", event.target.value)}
                  required
                >
                  <option value="" disabled>Select one</option>
                  <option value="independent">Yes - a management team runs it</option>
                  <option value="shared">Mostly - responsibility is shared</option>
                  <option value="important">An owner, founder or key person is important day to day</option>
                  <option value="critical">The business depends heavily on an owner or key person</option>
                  <option value="unknown">Not sure</option>
                </select>
                <span className="field-hint">
                  Used to explain continuity, handover and transition risk in the report.
                  If you are unsure, choose Not sure; we will treat it as a diligence point rather
                  than making you guess.
                </span>
              </label>
              <label htmlFor="customer-concentration">
                How much revenue comes from the largest customer?
                <select
                  id="customer-concentration"
                  name="customer_concentration"
                  defaultValue={String(valuationAnswers.customer_concentration ?? "")}
                  onChange={(event) => updateValuationQuestionSnapshot("customer_concentration", event.target.value)}
                  required
                >
                  <option value="" disabled>Select one</option>
                  <option value="under_10">Less than 10%</option>
                  <option value="10_to_25">10% to 25%</option>
                  <option value="over_25">More than 25%</option>
                  <option value="consumer_or_diversified">Consumer or highly diversified revenue</option>
                  <option value="unknown">Not sure</option>
                </select>
                <span className="field-hint">
                  Used to assess concentration risk that usually is not visible in accounts or public research.
                  If you do not know the exact percentage, choose Not sure; the report will record
                  the uncertainty as a diligence note rather than making you guess.
                </span>
              </label>
              <label htmlFor="revenue-quality">
                How predictable is revenue?
                <select
                  id="revenue-quality"
                  name="revenue_quality"
                  defaultValue={String(valuationAnswers.revenue_quality ?? "")}
                  onChange={(event) => updateValuationQuestionSnapshot("revenue_quality", event.target.value)}
                  required
                >
                  <option value="" disabled>Select one</option>
                  <option value="mostly_contract">Mostly contracted or recurring</option>
                  <option value="mixed">A mix of recurring and one-off work</option>
                  <option value="mostly_one_off">Mostly one-off or transactional</option>
                  <option value="unknown">Not sure</option>
                </select>
                <span className="field-hint">
                  Used to explain cash-flow reliability, contract security and recurring revenue quality.
                  Choose Not sure if contracts and repeat work are unclear; we will describe the
                  uncertainty instead of forcing a precise answer.
                </span>
              </label>
              <label htmlFor="revenue-outlook">
                What is the realistic revenue outlook for the next 12-24 months?
                <select
                  id="revenue-outlook"
                  name="revenue_outlook"
                  defaultValue={String(valuationAnswers.revenue_outlook ?? "")}
                  onChange={(event) => updateValuationQuestionSnapshot("revenue_outlook", event.target.value)}
                  required
                >
                  <option value="" disabled>Select one</option>
                  <option value="lower">Likely lower than today</option>
                  <option value="steady">Broadly steady</option>
                  <option value="modest_growth">Modest growth</option>
                  <option value="strong_growth">Strong growth backed by pipeline or contracts</option>
                  <option value="not_sure">Not sure - use my financial history</option>
                </select>
                <span className="field-hint">
                  If you are unsure, we will derive a conservative assumption from uploaded revenue history.
                </span>
              </label>
            </div>
            <details className="optional-research-details">
              <summary>Optional: add private valuation context</summary>
              <p>
                Use this only if there is a contract, signed pipeline, dispute, upcoming change or unusual risk
                that would matter to the valuation but would not appear in the accounts or public research.
              </p>
              <label htmlFor="private-context">
                Is there anything important the accounts or public research will not show?
                <textarea
                  id="private-context"
                  name="private_context"
                  rows={4}
                  maxLength={1200}
                  placeholder="Optional: key contracts, signed pipeline, upcoming changes, disputes, unusual risks or opportunities."
                  defaultValue={String(valuationAnswers.private_context ?? "")}
                />
                <span className="field-hint">
                  Keep this to a short note. It is optional and only used for valuation-relevant context that accounts and public research cannot show.
                </span>
              </label>
            </details>
            <details className="optional-research-details">
              <summary>Optional: strengthen the report evidence</summary>
              <p>
                These are the details that appear in a professional valuation report. Add what you know, or use
                <strong> Add supporting files </strong> above for forecasts, leases, pipeline evidence, organisation charts or source accounts.
                Leave anything unavailable blank; the report will label the limitation rather than fill it in.
              </p>
              <div className="valuation-question-grid">
                <ProfileContextPicker companyId={companyId} value={String(valuationAnswers.reviewed_business_profile ?? "")}
                  onChange={(value) => setValuationAnswers((current) => ({ ...current, reviewed_business_profile: value }))} />
                <label htmlFor="business-address">
                  Business / premises address
                  <input
                    id="business-address"
                    name="business_address"
                    placeholder="e.g. 139 Ridgway Street, Whanganui"
                    defaultValue={String(valuationAnswers.business_address ?? "")}
                  />
                </label>
                <label htmlFor="instructing-party">
                  Instructing party / intended recipient
                  <input
                    id="instructing-party"
                    name="instructing_party"
                    placeholder="e.g. Directors; lender; prospective purchaser"
                    defaultValue={String(valuationAnswers.instructing_party ?? "")}
                  />
                </label>
                <label htmlFor="valuation-date">
                  Preferred valuation date
                  <input
                    id="valuation-date"
                    name="valuation_date"
                    type="date"
                    defaultValue={String(valuationAnswers.valuation_date ?? "")}
                    aria-describedby="valuation-date-help"
                  />
                  <small id="valuation-date-help">For a historical valuation, use statements dated on or before this date.</small>
                </label>
                <label htmlFor="source-information" className="valuation-wide-field">
                  Source inventory
                  <textarea
                    id="source-information"
                    name="source_information"
                    rows={3}
                    placeholder="e.g. signed FY2025 accounts; draft FY2026 accounts; FY2027 budget; lease; management discussions"
                    defaultValue={String(valuationAnswers.source_information ?? "")}
                  />
                </label>
                <label htmlFor="operations-and-services" className="valuation-wide-field">
                  Operations and services
                  <textarea
                    id="operations-and-services"
                    name="operations_and_services"
                    rows={3}
                    placeholder="What the business does, its main services, customers and operating footprint"
                    defaultValue={String(valuationAnswers.operations_and_services ?? "")}
                  />
                </label>
                <label htmlFor="damodaran-industry" className="valuation-wide-field">
                  Valuation industry for review <span className="optional-label">Optional</span>
                  <select
                    id="damodaran-industry"
                    name="damodaran_industry"
                    value={reviewedIndustry}
                    onChange={(event) => {
                      const selected = event.target.value;
                      setReviewedIndustry(selected);
                      invalidateIndustryCheck();
                      setIndustryRationale("");
                      event.stopPropagation();
                      persistDraft({ ...initialDraft, valuationStage,
                        valuationAnswers: { ...valuationAnswers, ...visibleFormAnswers({ includeEmpty: true }),
                          damodaran_industry: selected, damodaran_industry_rationale: "" },
                      });
                    }}
                    disabled={!valuationIndustries}
                    aria-describedby="damodaran-industry-help"
                  >
                    <option value="">Select from business evidence</option>
                    {valuationIndustries?.industries.map((industry) => (
                      <option key={industry} value={industry}>{industry}</option>
                    ))}
                  </select>
                  <span className="field-hint" id="damodaran-industry-help">
                    Leave this blank to use business evidence. If you select an industry, an adviser should check that it fits the business. The report records the selection as a broad risk proxy.
                    {valuationIndustries ? ` Source: ${valuationIndustries.geography}, dated ${valuationIndustries.as_of_date}.` : ""}
                  </span>
                </label>
                <div className="valuation-wide-field">
                  <button type="button" className="button button-secondary" disabled={industryChecking} onClick={() => void checkValuationIndustry()}>
                    {industryChecking ? "Checking industry…" : "Check valuation industry fit"}
                  </button>
                  {industryCheck && <p role="status" className="field-hint">
                    {industryCheck.industry ? `${industryCheck.industry} · source date ${industryCheck.source_date}. ` : ""}
                    {industryCheck.status === "needs_review" ? `Review needed. ${industryCheck.message}` : industryCheck.message}
                    {industryCheck.total_unlevered_beta !== undefined && <>
                      {" "}Total unlevered beta {industryCheck.total_unlevered_beta.toFixed(4)} from {industryCheck.geography},
                      {" "}{industryCheck.source_firm_count} firms in the beta workbook, cell {industryCheck.source_cell}.
                      {" "}This broad industry estimate assumes an undiversified investor and requires review.
                    </>}
                  </p>}
                </div>
                {reviewedIndustry ? (
                  <label htmlFor="damodaran-industry-rationale" className="valuation-wide-field">
                    Why does this industry fit? <span className="optional-label">Optional</span>
                    <textarea id="damodaran-industry-rationale" name="damodaran_industry_rationale"
                      value={industryRationale} onChange={(event) => setIndustryRationale(event.target.value)}
                      maxLength={600} rows={3} placeholder="Describe the main activity and why this broad industry is a useful match."
                    />
                    <span className="field-hint">Your reason will be recorded for the adviser to review. Changing the industry clears this reason.</span>
                  </label>
                ) : null}
                {valuationIndustriesError ? (
                  <div className="valuation-wide-field" role="status">
                    <p>{valuationIndustriesError}</p>
                    <button type="button" className="btn-secondary" onClick={() => setIndustryRequest((request) => request + 1)}>
                      Retry industry list
                    </button>
                  </div>
                ) : null}
                <label htmlFor="forecast-pipeline-evidence" className="valuation-wide-field">
                  Forecast / pipeline support
                  <textarea
                    id="forecast-pipeline-evidence"
                    name="forecast_pipeline_evidence"
                    rows={3}
                    placeholder="What supports the forecast: signed contracts, near-contracted work, backlog, budget or management plan"
                    defaultValue={String(valuationAnswers.forecast_pipeline_evidence ?? "")}
                  />
                </label>
                <label htmlFor="premises-and-lease">
                  Premises / lease context
                  <textarea
                    id="premises-and-lease"
                    name="premises_and_lease"
                    rows={3}
                    placeholder="Owner-occupied or leased, related-party terms, expiry or recent changes"
                    defaultValue={String(valuationAnswers.premises_and_lease ?? "")}
                  />
                </label>
                <label htmlFor="management-continuity">
                  Management continuity
                  <textarea
                    id="management-continuity"
                    name="management_continuity"
                    rows={3}
                    placeholder="Who remains, key-person dependencies, handover or succession considerations"
                    defaultValue={String(valuationAnswers.management_continuity ?? "")}
                  />
                </label>
              </div>
            </details>
              </fieldset>

              <section className="valuation-next-step-note" aria-labelledby="valuation-next-step-title">
                <div>
                  <span className="eyebrow">What happens next</span>
                  <h3 id="valuation-next-step-title">Review earnings, then fill any information gaps</h3>
                  <p>
                    Next, review any one-off earnings adjustments. We will then ask relevant follow-ups
                    about recent trading, commitments and valuation support. AccountIQ calculates
                    the model and records its sources and assumptions for review.
                  </p>
                </div>
                <ol aria-label="Valuation preparation steps">
                  <li>
                    <strong>Now</strong>
                    <span>Five private facts</span>
                  </li>
                  <li>
                    <strong>Next</strong>
                    <span>Quick earnings check</span>
                  </li>
                  <li>
                    <strong>Then</strong>
                    <span>Tailored questions for details the accounts do not show</span>
                  </li>
                  <li>
                    <strong>Finally</strong>
                    <span>Research, model and report pack</span>
                  </li>
                </ol>
              </section>
            </>
          ) : (
            <>
              <section className="valuation-review-intro" aria-labelledby="earnings-review-title">
                <span className="eyebrow">Private facts complete</span>
                <h2 id="earnings-review-title">Review the earnings adjustments</h2>
                <p>
                  Review any candidate earnings adjustments already listed for this business, or
                  add one only if the uploaded accounts include a clear one-off, owner-specific or
                  non-operating item. This is separate from the five private answers because it
                  checks the earnings bridge rather than asking you to estimate technical valuation
                  assumptions.
                </p>
              </section>

              <details className="optional-research-details valuation-guidance-details">
                <summary>How to review an earnings adjustment</summary>
                <section className="earnings-review-reassurance" aria-label="Earnings review reassurance">
                  <div>
                    <strong>This is a review, not a finance test</strong>
                    <span>
                      Keep a suggested adjustment only if it genuinely applies to this upload. Remove it,
                      leave it blank or do nothing if you are unsure.
                    </span>
                  </div>
                  <div>
                    <strong>Do not forecast here</strong>
                    <span>
                      Future growth, pipeline upside and normal trading costs stay out of this check.
                      AccountIQ handles forecast assumptions separately.
                    </span>
                  </div>
                  <div>
                    <strong>Your private answers are saved</strong>
                    <span>
                      The five private answers are already captured. This step only confirms whether
                      the uploaded earnings need obvious one-off adjustments.
                    </span>
                  </div>
                </section>
              </details>

              <section className="valuation-answer-summary" aria-labelledby="valuation-answer-summary-title">
                <div className="valuation-answer-summary-header">
                  <div>
                    <span className="eyebrow">Captured from step 1</span>
                    <h3 id="valuation-answer-summary-title">Your five valuation answers</h3>
                    <p>
                      These are the private facts AccountIQ will use in the report. If anything
                      looks wrong, change the answers; otherwise you only need to check the earnings
                      adjustments below.
                    </p>
                  </div>
                  <button type="button" className="button button-secondary" onClick={goBack}>
                    Change answers
                  </button>
                </div>
                <dl>
                  {valuationAnswerSummary.map(([name, label]) => (
                    <div key={name}>
                      <dt>{label}</dt>
                      <dd>{valuationAnswerText(name, valuationAnswers[name])}</dd>
                    </div>
                  ))}
                </dl>
                {optionalValuationAnswers.length > 0 ? (
                  <div
                    className="valuation-context-summary"
                    aria-label="Research and private context to use"
                  >
                    <div>
                      <span className="eyebrow">Optional clues captured</span>
                      <h4>Research and private context to use</h4>
                      <p>
                        These do not add to the required five. They are shortcuts or private notes
                        AccountIQ will use to match the right business and explain valuation-relevant context.
                      </p>
                    </div>
                    <dl>
                      {optionalValuationAnswers.map((item) => (
                        <div key={item.name}>
                          <dt>{item.label}</dt>
                          <dd>{item.value}</dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                ) : null}
              </section>

              <details className="optional-research-details valuation-guidance-details">
                <summary>What is included when you prepare the report</summary>
                <section className="valuation-delivery-preview" aria-labelledby="valuation-delivery-preview-title">
                  <div>
                    <span className="eyebrow">When you click prepare</span>
                    <h3 id="valuation-delivery-preview-title">A draft with assumptions to review</h3>
                    <p>
                      AccountIQ will turn your upload, five private answers and public-source research
                      into a professional valuation pack that explains the calculation trail.
                    </p>
                  </div>
                  <ul>
                    <li>
                      <strong>Research trail</strong>
                      <span>Business context, market evidence and source URLs retained for review.</span>
                    </li>
                    <li>
                      <strong>Valuation model</strong>
                      <span>DCF, multiples cross-check, sensitivity analysis and risk factors.</span>
                    </li>
                    <li>
                      <strong>Report pack</strong>
                      <span>Browser report plus downloadable PDF with cover, contents, report letter, prepared-by identity and basis of preparation.</span>
                    </li>
                  </ul>
                </section>
              </details>

              {reportReadiness?.requires_debt_confirmation ? (
                <fieldset className="valuation-debt-confirmation" aria-describedby="debt-confirmation-help">
                  <legend>Confirm debt so we can calculate equity value</legend>
                  <p className="fieldset-intro">
                    {reportReadiness.debt_periods?.length
                      ? "AccountIQ found one or more borrowing lines, but cannot establish whether they include all interest-bearing debt at the valuation date. Check the latest accounts and debt schedule, including current and non-current loans, finance leases and shareholder loans."
                      : "AccountIQ did not identify an interest-bearing debt line in the latest balance sheet. Check the latest accounts and debt schedule before entering a total."} Enter $0 only if you have verified that the business has no interest-bearing borrowings.
                  </p>
                  <label htmlFor="debt-override-required">
                    Interest-bearing debt at valuation date ($)
                    <input
                      id="debt-override-required"
                      name="debt_override"
                      type="number"
                      min="0"
                      step="any"
                      required
                      aria-describedby="debt-confirmation-help"
                      defaultValue={String(valuationReviewAnswers.debt_override ?? "")}
                    />
                  </label>
                  <span id="debt-confirmation-help" className="field-hint">
                    Include bank loans, finance leases and shareholder loans that are interest-bearing.
                  </span>
                </fieldset>
              ) : null}

              {reportReadiness?.requires_cash_confirmation ? (
                <fieldset className="valuation-debt-confirmation" aria-describedby="cash-confirmation-help">
                  <legend>Confirm cash so we can calculate equity value</legend>
                  <p className="fieldset-intro">
                    The latest cash balance is missing, conflicting or negative.
                    Check the accounts and bank reconciliation. Enter available cash, or $0 if none remains after confirming any overdraft in debt.
                  </p>
                  <label htmlFor="cash-override-required">
                    Cash at valuation date ($)
                    <input
                      id="cash-override-required"
                      name="cash_override"
                      type="number"
                      min="0"
                      step="any"
                      required
                      aria-describedby="cash-confirmation-help"
                      defaultValue={String(valuationReviewAnswers.cash_override ?? "")}
                    />
                  </label>
                  <span id="cash-confirmation-help" className="field-hint">
                    Use cash and cash equivalents available to the business at the valuation date.
                  </span>
                </fieldset>
              ) : null}

              <fieldset>
                <legend>Check the earnings adjustments</legend>
                <p className="fieldset-intro">
                  Treat any pre-filled items as candidates. Keep only genuine one-off,
                  owner-specific or non-operating items that apply to this upload.
                  If you keep or add an adjustment, include a non-zero amount and a short rationale.
                </p>
                <div className="earnings-review-guide" aria-label="Earnings adjustment guidance">
                  <div>
                    <strong>Usually worth adjusting</strong>
                    <ul>
                      <li>One-off legal, restructuring or relocation costs</li>
                      <li>Owner salary that is clearly above or below market</li>
                      <li>Non-operating income, assets or expenses</li>
                    </ul>
                  </div>
                  <div>
                    <strong>Usually leave alone</strong>
                    <ul>
                      <li>Normal wages, rent, materials and recurring overheads</li>
                      <li>Expected future growth or pipeline assumptions</li>
                      <li>Anything already included in the uploaded accounts</li>
                    </ul>
                  </div>
                </div>
                {normalisations.length === 0 ? (
                  <p className="empty-state">No candidate adjustments are listed. Add one only if it is relevant.</p>
                ) : null}
                {normalisations.map((row) => (
                  <div className="normalisation-row" key={row.id}>
                    <label>
                      Label
                      <input
                        value={row.label}
                        maxLength={120}
                        onChange={(event) => updateNormalisation(row.id, "label", event.target.value)}
                      />
                    </label>
                    <label>
                      Amount ($)
                      <input
                        type="number"
                        value={row.amount}
                        onChange={(event) => updateNormalisation(row.id, "amount", event.target.value)}
                      />
                    </label>
                    <label>
                      Rationale
                      <input
                        value={row.rationale}
                        maxLength={300}
                        onChange={(event) => updateNormalisation(row.id, "rationale", event.target.value)}
                      />
                    </label>
                    <button type="button" className="button button-secondary" onClick={() => removeNormalisation(row.id)}>
                      Remove
                    </button>
                  </div>
                ))}
                <button type="button" className="button button-secondary" onClick={addNormalisation}>
                  Add an adjustment
                </button>
                <ProfileAdjustmentNotes companyId={companyId} rows={normalisations} onAdd={addProfileNormalisation} />
              </fieldset>

              <details className="advanced-valuation-details">
                <summary>Optional: adjust figures we should use</summary>
                <p>
                  Most people can leave these blank. Use them only when you know the uploaded
                  accounts need an override; otherwise AccountIQ uses the financial statements,
                  your answers, tailored follow-ups and researched market evidence.
                </p>
                <div className="valuation-question-grid">
                  <label htmlFor="replacement-manager-cost">
                    Annual replacement manager cost ($)
                    <input
                      id="replacement-manager-cost"
                      name="replacement_manager_cost"
                      type="number"
                      min="0"
                      step="any"
                      defaultValue={String(valuationReviewAnswers.replacement_manager_cost ?? "")}
                    />
                    <span className="field-hint">
                      Enter the full annual cost of the replacement role. AccountIQ deducts it from earnings.
                    </span>
                  </label>
                  <label htmlFor="owner-remuneration-replaced">
                    Annual owner remuneration being replaced ($)
                    <input
                      id="owner-remuneration-replaced"
                      name="owner_remuneration_replaced"
                      type="number"
                      min="0"
                      step="any"
                      defaultValue={String(valuationReviewAnswers.owner_remuneration_replaced ?? "")}
                    />
                    <span className="field-hint">
                      Enter only the owner pay already deducted in the base earnings that the replacement cost covers.
                      AccountIQ adds it back. Leave blank if none was expensed. Do not also add it in earnings adjustments.
                    </span>
                  </label>
                  {!reportReadiness?.requires_debt_confirmation ? (
                    <label htmlFor="debt-override">
                      Interest-bearing debt at valuation date ($)
                      <input
                        id="debt-override"
                        name="debt_override"
                        type="number"
                        min="0"
                        step="any"
                        defaultValue={String(valuationReviewAnswers.debt_override ?? "")}
                      />
                      <span className="field-hint">
                        Only needed if the uploaded statements do not show the debt balance to use.
                      </span>
                    </label>
                  ) : null}
                  {!reportReadiness?.requires_cash_confirmation ? (
                    <label htmlFor="cash-override">
                      Cash at valuation date ($)
                      <input
                        id="cash-override"
                        name="cash_override"
                        type="number"
                        min="0"
                        step="any"
                        defaultValue={String(valuationReviewAnswers.cash_override ?? "")}
                      />
                      <span className="field-hint">
                        Only needed if the uploaded statements do not show the cash balance to use.
                      </span>
                    </label>
                  ) : null}
                  <label htmlFor="surplus-assets">
                    Surplus or non-operating assets ($)
                    <input
                      id="surplus-assets"
                      name="surplus_assets"
                      type="number"
                      min="0"
                      step="any"
                      defaultValue={String(valuationReviewAnswers.surplus_assets ?? "")}
                    />
                    <span className="field-hint">
                      Include assets not required to operate the business. Exclude cash already included in the cash balance.
                    </span>
                  </label>
                  <label htmlFor="custom-growth-rate">
                    Specific supported annual revenue growth (%)
                    <input
                      id="custom-growth-rate"
                      name="custom_growth_rate"
                      type="number"
                      min="-50"
                      max="100"
                      step="0.1"
                      defaultValue={String(valuationReviewAnswers.custom_growth_rate ?? "")}
                    />
                    <span className="field-hint">
                      Leave blank unless you have a specific supported forecast; otherwise we use
                      your outlook and uploaded revenue history.
                    </span>
                  </label>
                </div>
              </details>
              <details className="advanced-valuation-details" open={workingCapitalDetailsOpen}
                onToggle={(event) => setWorkingCapitalDetailsOpen(event.currentTarget.open)}>
                <summary>{reportReadiness?.working_capital_review_required ? "Review the working-capital assumption" : "Optional: documented working-capital assumption"}</summary>
                {reportReadiness?.working_capital_review_required ? <p className="alert alert-warning">
                  The statements do not establish a complete operating working-capital ratio. Provide a supported forecast estimate to prepare the valuation. Enter 0% only if the evidence supports it.
                </p> : null}
                <p>Use the statement-based ratio when available. If the statements do not separate operating balances, enter a forecast ratio supported by a budget or other evidence. A negative ratio is possible.</p>
                <div className="valuation-question-grid">
                  <label>Working-capital basis
                    <select name="wc_basis" value={useReviewedWorkingCapital ? "adviser_estimate" : "statements"} onChange={(event) => {
                      const visible = visibleFormAnswers({ includeEmpty: true });
                      setValuationReviewAnswers((current) => ({ ...current, ...visible }));
                      setUseReviewedWorkingCapital(event.target.value === "adviser_estimate");
                    }}>
                      <option value="statements" disabled={Boolean(reportReadiness?.working_capital_review_required)}>Statement-based ratio</option>
                      <option value="adviser_estimate">Documented forecast estimate</option>
                    </select>
                  </label>
                  {useReviewedWorkingCapital ? <>
                    <label>Operating working capital / revenue (%)
                      <input name="wc_ratio_pct" type="number" min="-100" max="100" step="0.01"
                        defaultValue={String(valuationReviewAnswers.wc_ratio_pct ?? "")} />
                    </label>
                    <label>Working-capital source date
                      <input name="wc_as_of" type="date" defaultValue={String(valuationReviewAnswers.wc_as_of ?? "")} />
                    </label>
                    <label className="valuation-wide-field">Working-capital source and basis
                      <textarea name="wc_source" rows={3} maxLength={600}
                        placeholder="Identify the budget, operating balances or other evidence supporting the ratio."
                        defaultValue={String(valuationReviewAnswers.wc_source ?? "")} />
                    </label>
                    <label className="valuation-wide-field">
                      <input name="wc_confirmed" type="checkbox" value="true"
                        defaultChecked={valuationReviewAnswers.wc_confirmed === true || valuationReviewAnswers.wc_confirmed === "true"} />
                      I checked that the forecast ratio excludes cash and interest-bearing debt.
                    </label>
                    <p className="field-hint valuation-wide-field">The ratio applies to forecast revenue. The report records the supplied evidence for independent review.</p>
                  </> : null}
                </div>
              </details>
              <details className="advanced-valuation-details" open={financingDetailsOpen}
                onToggle={(event) => setFinancingDetailsOpen(event.currentTarget.open)}>
                <summary>Optional: adviser financing assumptions</summary>
                <p>The default uses an all-equity operating return. A financed valuation needs a supported target market-value debt/equity ratio and current borrowing cost. Book balances do not establish target market values.</p>
                <div className="valuation-question-grid">
                  <label>
                    Financing basis
                    <select name="finance_basis" value={financingBasis} onChange={(event) => {
                      // Keep the entered assumptions if the adviser switches basis and returns.
                      const visible = visibleFormAnswers({ includeEmpty: true });
                      setValuationReviewAnswers((current) => ({ ...current, ...visible }));
                      setFinancingBasis(event.target.value);
                    }}>
                      <option value="all_equity">All-equity operating basis</option>
                      <option value="market_value_financed">Market-value financed WACC</option>
                    </select>
                  </label>
                  {financingBasis === "market_value_financed" ? <>
                    <label>Target market-value debt / equity (%)
                      <input name="finance_target_de_pct" type="number" min="0" max="1000" step="any"
                        defaultValue={String(valuationReviewAnswers.finance_target_de_pct ?? "")} />
                      <span className="field-hint">Debt divided by equity, not debt as a share of total capital.</span>
                    </label>
                    <label>Pre-tax cost of debt (%)
                      <input name="finance_cost_of_debt_pct" type="number" min="0" max="100" step="any"
                        defaultValue={String(valuationReviewAnswers.finance_cost_of_debt_pct ?? "")} />
                    </label>
                    <label>Forecast and financing tax rate (%)
                      <input name="finance_tax_pct" type="number" min="0" max="99" step="any"
                        defaultValue={String(valuationReviewAnswers.finance_tax_pct ?? "28")} />
                    </label>
                    <label>Financing source date
                      <input name="finance_as_of" type="date" defaultValue={String(valuationReviewAnswers.finance_as_of ?? "")} />
                    </label>
                    <label className="valuation-wide-field">Source and basis
                      <textarea name="finance_source" rows={3} maxLength={600}
                        placeholder="Identify the evidence for target market values, borrowing cost and tax rate."
                        defaultValue={String(valuationReviewAnswers.finance_source ?? "")} />
                    </label>
                    <label className="valuation-wide-field">
                      <input name="finance_confirmed" type="checkbox" value="true"
                        defaultChecked={valuationReviewAnswers.finance_confirmed === true || valuationReviewAnswers.finance_confirmed === "true"} />
                      I checked the target market values, current debt cost and tax assumption.
                    </label>
                    <p className="field-hint valuation-wide-field">These assumptions will be disclosed as supplied by the account user and require independent review. Actual debt still enters the equity bridge separately.</p>
                  </> : null}
                </div>
              </details>
            </>
          )}
        </>
      )}

      <div className="wizard-actions">
        <button type="button" className="button button-secondary" onClick={goBack}>
          Back
        </button>
        <button type="submit" className="button button-primary" disabled={loading}>
          {loading
            ? "Preparing..."
            : valuationStage === "questions"
              ? "Review earnings adjustments"
              : "Continue to valuation questions"}
        </button>
      </div>
    </form>
  );
}
