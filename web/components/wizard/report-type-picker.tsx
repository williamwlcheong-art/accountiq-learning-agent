import Link from "next/link";
import { describeReadinessIssues } from "@/lib/report-readiness";

export const WIZARD_REPORT_TYPES = [
  {
    key: "valuation_advisory",
    name: "Valuation Advisory",
    desc: "Indicative business value using a cash-flow model and a multiple cross-check, with assumptions and limitations shown in the report.",
    available: true,
    status: "By arrangement",
  },
  {
    key: "bank_credit_paper",
    name: "Bank Credit Paper",
    desc: "Lender-style credit paper using uploaded financials, business and sector research, security, LVR, funding cost and debt-capacity analysis.",
    available: true,
    status: "By arrangement",
  },
  {
    key: "financial_forecast",
    name: "Financial Forecast",
    desc: "A separate professional forecast report is planned. The interactive three-year scenario model is available above for income, cash-flow and selected balance-sheet analysis.",
    available: false,
    status: "Coming soon",
  },
  {
    key: "capital_raising",
    name: "Capital Raising Document",
    desc: "Investor-ready summary covering business model, financials, growth strategy, and use of funds.",
    available: false,
    status: "Coming soon",
  },
  {
    key: "information_memorandum",
    name: "Information Memorandum",
    desc: "Full sale document covering business overview, operations, financials, and growth opportunities.",
    available: false,
    status: "Coming soon",
  },
] as const;

export type WizardReportType = (typeof WIZARD_REPORT_TYPES)[number]["key"];
export const SELF_SERVE_REPORT_TYPE: WizardReportType = "valuation_advisory";

type ReportTypePickerProps = {
  pilotMode?: boolean;
  allowByArrangement?: boolean;
  checkoutOpen?: boolean;
  selected: WizardReportType | null;
  onSelect: (reportType: WizardReportType) => void;
  readiness?: Partial<Record<WizardReportType, ReportReadiness>> | null;
};

export type ReportReadiness = {
  ready: boolean;
  issues: string[];
  warnings: string[];
  follow_up_items: Array<{ label: string; impact: string }>;
  requires_debt_confirmation?: boolean;
  debt_periods?: string[];
  requires_cash_confirmation?: boolean;
  requires_maintenance_capex_confirmation?: boolean;
  working_capital_review_required?: boolean;
  annual_pnl_confirmation_periods?: Array<{ period: string; label: string }>;
};

export function ReportTypePicker({ selected, onSelect, readiness, pilotMode = false, allowByArrangement = false, checkoutOpen = false }: ReportTypePickerProps) {
  return (
    <div className="report-type-list">
      {WIZARD_REPORT_TYPES.filter((reportType) => !pilotMode || reportType.key === "valuation_advisory").map((reportType) => {
        const isSelected = selected === reportType.key;
        const isByArrangement = reportType.status === "By arrangement";
        const operatorOnly = reportType.key === "bank_credit_paper" && !allowByArrangement;
        const selectable = reportType.available && !operatorOnly;
        const reportReadiness = readiness?.[reportType.key];
        const className = [
          "report-type-card",
          isSelected ? "selected" : "",
          selectable ? "" : "disabled",
        ].filter(Boolean).join(" ");

        return (
          <button
            key={reportType.key}
            type="button"
            className={className}
            aria-pressed={selectable ? isSelected : undefined}
            onClick={() => {
              if (selectable) onSelect(reportType.key);
            }}
            disabled={!selectable}
          >
            <span className="report-type-card-header">
              <span className="report-type-name">{reportType.name}</span>
              <span className={[
                "report-type-badge",
                selectable && !isByArrangement ? "live" : "",
                isByArrangement ? "arrangement" : "",
              ].filter(Boolean).join(" ")}>
                {pilotMode ? "Operator review required" : reportType.status}
              </span>
            </span>
            <small>{reportType.desc}</small>
            {operatorOnly ? (
              <small className="report-type-unavailable">
                Online checkout is currently limited to Valuation Advisory. Bank Credit Papers are arranged directly with an AccountIQ operator.
              </small>
            ) : !reportType.available ? (
              <small className="report-type-unavailable">
                This professional pack is still on the roadmap.
              </small>
            ) : reportReadiness ? (
              <small className={reportReadiness.ready ? "report-type-readiness ready" : "report-type-readiness needs-info"}>
                {reportReadiness.ready
                  ? reportReadiness.requires_debt_confirmation || reportReadiness.requires_cash_confirmation
                    ? `Confirm ${reportReadiness.requires_debt_confirmation && reportReadiness.requires_cash_confirmation ? "debt and cash" : reportReadiness.requires_debt_confirmation ? "debt" : "cash"} before calculating equity value`
                    : "Core financial information is ready"
                  : `Needs more financial information: ${describeReadinessIssues(reportReadiness.issues)}.`}
              </small>
            ) : null}
          </button>
        );
      })}
      <p className="report-availability-note" role="note" aria-label="Report access and pricing">
        {checkoutOpen
          ? "Secure checkout is open for Valuation Advisory. Human review is included only when it is part of your agreed scope. "
          : "Report preparation is available to users with an agreed engagement. Checkout is not open, and website prices are proposals rather than charges. Human review is included only when it is part of your agreed scope. "}
        <Link href="/#pricing" target="_blank" rel="noreferrer">Review proposed scope and pricing (opens in a new tab)</Link>.
      </p>
    </div>
  );
}
