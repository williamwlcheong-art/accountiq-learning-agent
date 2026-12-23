"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { ApiError, apiFetch } from "@/lib/api-client";
import type { ReportStatus } from "@/types/domain";

type ReportStatusCardProps = {
  reportId: number;
  userEmail: string;
  operatorMode?: boolean;
  onAddDocuments?: () => void;
  onReuseAccounts?: () => void;
  onReviewDetails?: () => void;
  reusingAccounts?: boolean;
};

export function ReportStatusCard({ reportId, userEmail, operatorMode = false, onAddDocuments, onReuseAccounts, onReviewDetails, reusingAccounts }: ReportStatusCardProps) {
  const router = useRouter();
  const [status, setStatus] = useState<ReportStatus | null>(null);
  const [statusCheckError, setStatusCheckError] = useState("");
  const [unavailable, setUnavailable] = useState(false);
  const [error, setError] = useState("");
  const [retrying, setRetrying] = useState(false);
  const [pollRestart, setPollRestart] = useState(0);

  useEffect(() => {
    let cancelled = false;
    let inFlight = false;
    let terminal = false;
    let timer: number | undefined;
    let controller: AbortController | undefined;
    let deadline: number | undefined;

    async function loadStatus() {
      if (cancelled || inFlight || terminal) return;
      window.clearTimeout(timer);
      inFlight = true;
      let keepPolling = true;
      controller = new AbortController();
      const requestController = controller;
      deadline = window.setTimeout(() => requestController.abort(), 20_000);
      try {
        const nextStatus = await apiFetch<ReportStatus>(`/wizard/report/${reportId}/status`, {
          signal: requestController.signal,
        });
        if (cancelled) return;
        setStatus(nextStatus);
        setUnavailable(false);
        setStatusCheckError("");
        setError("");
        if (nextStatus.status === "failed" || nextStatus.status === "payment_failed" ||
            (nextStatus.status === "done" && nextStatus.delivery_status !== "awaiting_review")) {
          keepPolling = false;
        }
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          keepPolling = false;
          terminal = true;
          router.replace("/login");
          return;
        }
        if (err instanceof ApiError && (err.status === 403 || err.status === 404)) {
          keepPolling = false;
          terminal = true;
          setStatus(null);
          setStatusCheckError("");
          setUnavailable(true);
          return;
        }
        setStatusCheckError("We couldn't update the report status. Your application is saved, and we'll keep trying automatically.");
      } finally {
        window.clearTimeout(deadline);
        controller = undefined;
        inFlight = false;
        if (!cancelled && keepPolling) timer = window.setTimeout(loadStatus, 3000);
      }
    }

    function resumeStatus() {
      if (document.visibilityState === "visible") void loadStatus();
    }
    window.addEventListener("focus", resumeStatus);
    document.addEventListener("visibilitychange", resumeStatus);
    void loadStatus();

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
      window.clearTimeout(deadline);
      controller?.abort();
      window.removeEventListener("focus", resumeStatus);
      document.removeEventListener("visibilitychange", resumeStatus);
    };
  }, [reportId, router, pollRestart]);

  async function retry() {
    setRetrying(true);
    setError("");
    try {
      const nextStatus = await apiFetch<ReportStatus>(`/wizard/report/${reportId}/retry`, { method: "POST" });
      setStatus(nextStatus);
      setPollRestart((value) => value + 1);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.replace("/login");
        return;
      }
      setError(err instanceof Error ? err.message : "Retry failed.");
    } finally {
      setRetrying(false);
    }
  }

  async function openCheckout() {
    setRetrying(true);
    setError("");
    try {
      const result = await apiFetch<{ checkout_url: string | null }>(`/wizard/report/${reportId}/checkout`, { method: "POST" });
      if (result.checkout_url) window.location.assign(result.checkout_url);
      else setError("Checkout is still being confirmed. The saved request is safe to retry in a moment.");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.replace("/login");
        return;
      }
      setError(err instanceof Error ? err.message : "Secure checkout could not be opened.");
    } finally {
      setRetrying(false);
    }
  }

  function retryStatusCheck() {
    setStatusCheckError("");
    setUnavailable(false);
    setPollRestart((value) => value + 1);
  }

  function statusCheckNotice() {
    return statusCheckError ? (
      <div role="alert" className="alert alert-warning">
        <strong>We couldn&apos;t update the report status</strong>
        <p>Your application is saved. We&apos;ll keep trying automatically.</p>
        <button type="button" className="button button-secondary" onClick={retryStatusCheck}>
          Check status again
        </button>
      </div>
    ) : null;
  }

  const currentStatus = status?.status ?? "queued";
  const isDone = currentStatus === "done";
  const isFailed = currentStatus === "failed";
  const isPaymentFailed = currentStatus === "payment_failed";
  const isPendingPayment = currentStatus === "pending_payment";
  const isValuationReport = status?.report_type === "valuation_advisory";
  const isCreditReport = status?.report_type === "bank_credit_paper";
  const isDemoReport = Boolean(status?.demo_mode);
  const isEvidenceReport = status?.generation_mode === "evidence";
  const informationReview = status?.information_review;
  const heading = !status
    ? statusCheckError ? "Report status temporarily unavailable" : "Checking your report status"
    : isPendingPayment
    ? "Complete payment to start your valuation"
    : isPaymentFailed
      ? "Payment was not completed"
      : isDone
    ? isValuationReport
      ? "Your valuation report is ready"
      : isCreditReport
        ? "Your bank credit paper is ready"
        : "Your report is ready"
    : isFailed
      ? isValuationReport
        ? "We paused this valuation report"
        : isCreditReport
          ? "We paused this bank credit paper"
          : "Your report needs attention"
      : isValuationReport
        ? "Preparing your valuation report"
        : isCreditReport
          ? "Preparing your bank credit paper"
          : "Your report is being prepared";
  const readableStatus = !status
    ? statusCheckError ? "Unavailable" : "Checking"
    : {
    queued: "Queued",
    pending_payment: "Awaiting payment",
    payment_failed: "Payment not completed",
    generating: "Building report",
    researching: isDemoReport
      ? "Preparing simulated evidence"
      : isEvidenceReport
        ? "Collecting approved public-source evidence"
      : isCreditReport
        ? "Researching client and credit evidence"
        : "Researching market evidence",
    done: "Ready",
    failed: "Needs attention",
  }[currentStatus] ?? currentStatus;
  const valuationStatusMessage = !status
    ? "AccountIQ is checking the latest status of your saved application. "
    : isPendingPayment
    ? "Your valuation application is saved. Complete secure checkout to start report generation. "
    : isPaymentFailed
      ? "Payment was not completed, and report generation has not started. Your application is saved so you can reopen checkout. "
      : isDone
    ? isDemoReport
      ? "AccountIQ has prepared your labelled demo valuation pack from the uploaded financials, your answers and tailored follow-ups, earnings review, simulated public research, valuation model and report-letter front matter. "
      : isEvidenceReport
        ? "AccountIQ has prepared your evidence-mode valuation pack from the uploaded financials, private answers, earnings review, approved public sources and valuation model. "
      : "AccountIQ has prepared your source-backed valuation pack from the uploaded financials, your answers and tailored follow-ups, earnings review, market research, valuation model and report-letter front matter. "
    : isDemoReport
      ? "AccountIQ is combining your financial upload, private answers, simulated public research, valuation modelling, report-letter front matter and PDF formatting to prepare a labelled demo valuation pack. "
      : isEvidenceReport
        ? "AccountIQ is combining your financial upload, private answers, approved public-source evidence and valuation modelling to prepare an evidence-mode valuation pack. "
      : "AccountIQ is combining your financial upload, private answers, market research, valuation modelling, report-letter front matter and PDF formatting to prepare a source-backed valuation pack. ";
  const genericStatusMessage = !status
    ? "AccountIQ is checking the latest status of your saved application. "
    : isDone
    ? isCreditReport
      ? "Your bank credit paper is ready to review. "
      : "Your report is ready to review. "
    : isCreditReport
      ? "AccountIQ is combining your uploaded financials, business and sector research, facility terms, LVR, security and debt-capacity calculations to prepare the credit paper. "
      : "We are preparing your report. ";
  const reportStatusDetail = isPendingPayment || isPaymentFailed
    ? "AccountIQ starts report generation only after Stripe verifies the payment. Returning from checkout does not itself confirm payment."
    : status?.manual_delivery
    ? "This pilot uses operator review and manual delivery. No customer email is sent automatically."
    : isDone
    ? "You can review it online, download the PDF and use the basis/source sections to see what the conclusion relies on."
    : (
      <>
        Your report is saved to <a href="/account">My reports</a> for <strong>{userEmail}</strong>. You can return there to check progress.
      </>
    );
  const valuationEvidenceTrail = isDone
    ? isDemoReport
      ? "The report shows the calculation trail, assumptions and labelled demo source URLs."
      : "The report shows the calculation trail, assumptions and retained source URLs."
    : isDemoReport
      ? "The report will show the calculation trail, assumptions and labelled demo source URLs."
      : "The report will show the calculation trail, assumptions and retained source URLs.";
  const packEyebrow = isDone ? "Report pack ready" : isPendingPayment || isPaymentFailed ? "Application saved" : "Report pack being prepared";
  const packSummary = isDone
    ? "AccountIQ has turned the upload, your answers, tailored follow-ups and earnings review into the core pages a professional valuation reader expects."
    : isPendingPayment || isPaymentFailed
      ? "Your submitted financials and answers are saved. Research and modelling begin after payment is verified."
      : "AccountIQ is turning the upload, your answers, tailored follow-ups and earnings review into the core pages a professional valuation reader expects.";

  const valuationStepState = (step: "answers" | "research" | "model" | "delivery") => {
    if (isFailed) return "pending";
    if (isDone) return "complete";
    if (step === "answers") return "complete";
    if (currentStatus === "researching" && step === "research") return "current";
    if (currentStatus === "generating" && step === "research") return "complete";
    if (currentStatus === "generating" && step === "model") return "current";
    if (currentStatus === "queued" && step === "research") return "pending";
    return "pending";
  };

  const creditStepState = (step: "inputs" | "research" | "analysis" | "delivery") => {
    if (isFailed) return "pending";
    if (isDone) return "complete";
    if (step === "inputs") return "complete";
    if (currentStatus === "researching" && step === "research") return "current";
    if (currentStatus === "generating" && step === "research") return "complete";
    if (currentStatus === "generating" && step === "analysis") return "current";
    return "pending";
  };

  if (unavailable) {
    return <section className="wizard-card">
      <h2>Report unavailable</h2>
      <p role="alert">This report could not be found or is no longer available to this account.</p>
      <a className="button button-primary" href="/account">Back to my reports</a>
      <button type="button" className="button button-secondary" onClick={retryStatusCheck}>Check access again</button>
    </section>;
  }

  if (isDone && status?.delivery_status === "awaiting_review") {
    if (status.purchase_status === "paid") {
      return <section className="wizard-card">
        <h2>Payment received — report under professional review</h2>
        {statusCheckNotice()}
        <p>Your report draft has been generated and is being checked before release. It is not available to download yet.</p>
        <p>Your uploaded files and answers are saved. This page will show when the reviewed report is released.</p>
        <button className="button button-secondary" onClick={retryStatusCheck}>Refresh review status</button>
      </section>;
    }
    return <section className="wizard-card">
      <h2>Report generated — awaiting operator review</h2>
      {statusCheckNotice()}
      <p>The draft has not been released. An operator must check the evidence and final PDF, record payment or an authorised waiver, and approve this version before delivery.</p>
      <p>No ready email has been sent. Your uploaded files and answers are saved.</p>
      {operatorMode ? <a className="button button-secondary" href="/admin/pilot">Open operator review</a> : null}
      <button className="button button-secondary" onClick={retryStatusCheck}>Refresh release status</button>
    </section>;
  }

  return (
    <section className="wizard-card">
      <h2>{heading}</h2>
      {isDone && informationReview ? <aside className="alert alert-info" aria-label="Report information review">
        <strong>{informationReview.status === "needs_information" ? "Preliminary draft — information outstanding" : "Management answers captured — adviser review required"}</strong>
        <p>{informationReview.review_note}</p>
        {informationReview.gaps.length ? <>
          <p>{informationReview.gaps.length} information {informationReview.gaps.length === 1 ? "gap is" : "gaps are"} listed in the report.</p>
          <ul>{informationReview.gaps.slice(0, 3).map((gap) => <li key={gap.key}>{gap.label}</li>)}</ul>
          <details className="report-review-checklist">
            <summary>Review actions and why they matter</summary>
            <ol>{informationReview.gaps.map((gap) => <li key={gap.key}>
              <strong>{gap.label}</strong>
              {informationReview.blocking_gaps?.some((item) => item.key === gap.key) ? <span> · Required before finalising</span> : null}
              <p><strong>Next action</strong> {gap.action}</p>
              <p><strong>Why it matters</strong> {gap.impact}</p>
            </li>)}</ol>
          </details>
          {!onReviewDetails ? <p>To prepare a revised report, open <a href="/workspace">your workspace</a> and use the business’s saved statements. The existing report stays unchanged.</p> : null}
        </> : null}
        {onReviewDetails ? <button type="button" className="button button-secondary" onClick={onReviewDetails} disabled={reusingAccounts}>Update answers using these accounts</button> : null}
      </aside> : null}

      {isDone ? (
        <div className="wizard-done">
          <p>
            {isValuationReport
              ? "Your valuation report is ready to review online or download as a PDF."
              : isCreditReport
                ? "Your bank credit paper is ready to review online or download as a PDF."
              : "Your report is ready."}
          </p>
          <div className="wizard-delivery-actions">
            <a className="button button-primary" href={`/api/backend/wizard/report/${reportId}/view`} target="_blank" rel="noreferrer">
              Open report
            </a>
            <a className="button button-secondary" href={`/api/backend/wizard/report/${reportId}/pdf`} download>
              Download PDF
            </a>
            {onAddDocuments ? (
              <button type="button" className="button button-secondary" onClick={onAddDocuments}>
                Add supporting files
              </button>
            ) : null}
            {onReuseAccounts ? (
              <button type="button" className="button button-secondary" onClick={onReuseAccounts} disabled={reusingAccounts}>
                {reusingAccounts ? "Opening your accounts..." : "Prepare another report from these accounts"}
              </button>
            ) : null}
          </div>
          {status?.delivery_status !== "awaiting_review" && status?.report_glance ? (
            <section className="report-glance" aria-label="Published headline figures">
              <h3>Published headline figures</h3>
              <p>These figures are copied from the report’s executive summary. Open the report for the full basis, assumptions and limitations.</p>
              <p className="field-hint">{status.report_glance.currency === "NZD"
                ? "Monetary amounts are in New Zealand dollars (NZD)."
                : "Check the full report for the currency of monetary amounts."}</p>
              <div className="report-glance-rows">{status.report_glance.rows.map((row) => <div key={row[0]}>
                <h4>{row[0]}</h4>
                <dl>{row.slice(1).map((cell, index) => <div key={index}>
                  <dt>{status.report_glance?.headers[index + 1]}</dt><dd>{cell}</dd>
                </div>)}</dl>
              </div>)}</div>
              {isCreditReport && <p className="field-hint">A gross screening ceiling is before existing obligations. It does not establish additional borrowing capacity or lender approval.</p>}
            </section>
          ) : null}
          {isValuationReport ? (
            <div className="wizard-delivery-guide" aria-label="How to use the valuation report pack">
              <div>
                <strong>Review online first</strong>
                <span>Use the browser report to check the valuation snapshot, report letter, basis of preparation and source trail.</span>
              </div>
              <div>
                <strong>Review assumptions before sharing</strong>
                <span>Confirm the industry selection, earnings adjustments and forecast assumptions before relying on or sharing the valuation conclusion.</span>
              </div>
            </div>
          ) : null}
          {isCreditReport ? (
            <div className="wizard-delivery-guide" aria-label="How to use the credit paper">
              <div>
                <strong>Use this as a screening paper</strong>
                <span>Before lender review, obtain current management accounts, the debt schedule and payout letters, and current security evidence or appraisals.</span>
              </div>
              <div>
                <strong>Clear the conditions before committee</strong>
                <span>Confirm borrower and guarantor details, AR/AP or stock ageing where relevant, tax status, insurance and signed lender terms.</span>
              </div>
            </div>
          ) : null}
        </div>
      ) : null}


      {error ? (
        <div role="alert" className="alert alert-error">
          {error}
        </div>
      ) : null}
      {statusCheckNotice()}

      {isDemoReport ? (
        <div className="alert alert-info">
          <strong>Demo report</strong>
          <p>
            This report uses your uploaded financial extraction with simulated
            public research and simulated report conclusions. It demonstrates
            the finished experience and is not for reliance.
          </p>
        </div>
      ) : null}

      {isEvidenceReport ? (
        <div className="alert alert-info">
          <strong>Sources and assumptions</strong>
          <p>
            AccountIQ uses your uploaded financials, business and borrowing answers, and the public URLs approved in the
            intake. The report records what was retrieved and does not present model conventions
            as independently researched market facts.
          </p>
        </div>
      ) : null}

      {!isFailed ? (
        <p>
          {isValuationReport
            ? valuationStatusMessage
            : genericStatusMessage}
          {reportStatusDetail}
        </p>
      ) : null}
      {status && !isDone && !isFailed && !isPaymentFailed && !isPendingPayment ? (
        <button type="button" className="button button-secondary" onClick={retryStatusCheck}>
          Check status now
        </button>
      ) : null}

      <p className={`status-pill status-${currentStatus}`}>Status: {readableStatus}</p>

      {isValuationReport && (isPendingPayment || isPaymentFailed) ? (
        <div className="alert alert-info" aria-label="Payment status">
          <strong>{isPaymentFailed ? "Payment needs another attempt" : "Report generation is waiting for payment"}</strong>
          <p>Your statements and answers are saved. Report calculations and research have not started.</p>
          <button type="button" className="button button-primary" onClick={() => void openCheckout()} disabled={retrying}>
            {retrying ? "Opening secure checkout…" : isPaymentFailed ? "Try checkout again" : "Open secure checkout"}
          </button>
        </div>
      ) : null}

      {isValuationReport && !isFailed && !isPendingPayment && !isPaymentFailed ? (
        <>
          <ol className="valuation-prep-steps" aria-label="Valuation report preparation steps">
            <li className={`valuation-prep-step valuation-prep-step-${valuationStepState("answers")}`}>
              <strong>Upload and private inputs captured</strong>
              <span>We have the financial statements and the short private-fact intake.</span>
            </li>
            <li className={`valuation-prep-step valuation-prep-step-${valuationStepState("research")}`}>
              <strong>{isDemoReport ? "Simulated research and market evidence" : isEvidenceReport ? "Approved public-source evidence" : "Research and market evidence"}</strong>
              <span>
                {isDemoReport
                  ? "We use simulated public-source context and sample valuation evidence, retaining labelled demo source URLs for review."
                  : isEvidenceReport
                    ? "We fetch only the company website and public URLs you approved, retaining retrieval status and source URLs for review."
                  : "We match the business to public sources, market context and valuation evidence, retaining source URLs for review."}
              </span>
            </li>
            <li className={`valuation-prep-step valuation-prep-step-${valuationStepState("model")}`}>
              <strong>Valuation calculations and quality checks</strong>
              <span>AccountIQ calculates the valuation range, cross-checks, sensitivity analysis and assumption/source trail.</span>
            </li>
            <li className={`valuation-prep-step valuation-prep-step-${valuationStepState("delivery")}`}>
              <strong>Report and PDF delivery</strong>
              <span>The finished report is formatted with a professional cover, contents, report letter, prepared-by identity, basis of preparation, browser review, PDF formatting and PDF download.</span>
            </li>
          </ol>

          <aside className="valuation-wait-reassurance" aria-label="Valuation preparation reassurance">
            <strong>Your answers are saved for review</strong>
            <ul>
              <li>Your answers, tailored follow-ups and earnings review are saved.</li>
              <li>AccountIQ calculates the model and identifies assumptions that need confirmation.</li>
              <li>{valuationEvidenceTrail}</li>
            </ul>
          </aside>

          <section className="valuation-pack-preview" aria-labelledby="valuation-pack-preview-title">
            <div>
              <span className="eyebrow">{packEyebrow}</span>
              <h3 id="valuation-pack-preview-title">A valuation draft with calculations and sources</h3>
              <p>{packSummary}</p>
            </div>
            <ul>
              <li>
                <strong>Front matter</strong>
                <span>Cover, contents, report letter, prepared-by identity, basis of preparation and reliance limits.</span>
              </li>
              <li>
                <strong>Valuation workpapers</strong>
                <span>DCF, WACC, multiples cross-check, equity bridge and sensitivity.</span>
              </li>
              <li>
                <strong>Evidence trail</strong>
                <span>
                  {isDemoReport
                    ? "Management input trail, labelled demo source URLs, sample comparable evidence and PDF delivery."
                    : isEvidenceReport
                      ? "Management input trail, approved public-source URLs, evidence boundaries and PDF delivery."
                    : "Management input trail, public source URLs, comparable evidence and PDF delivery."}
                </span>
              </li>
            </ul>
          </section>
        </>
      ) : null}

      {isCreditReport && !isFailed && !isPendingPayment && !isPaymentFailed ? (
        <>
          <ol className="valuation-prep-steps credit-prep-steps" aria-label="Credit paper preparation steps">
            <li className={`valuation-prep-step credit-prep-step-${creditStepState("inputs")}`}>
              <strong>Financials and lender inputs captured</strong>
              <span>We have the accounts, facility request, repayment profile, security and covenant choices.</span>
            </li>
            <li className={`valuation-prep-step credit-prep-step-${creditStepState("research")}`}>
              <strong>{isDemoReport ? "Simulated client and sector context" : isEvidenceReport ? "Approved public-source evidence" : "Client and credit context"}</strong>
              <span>
                {isDemoReport
                  ? "Demo context is labelled and kept separate from the uploaded financial evidence."
                  : isEvidenceReport
                    ? "Only the website and public links you approved are retained as evidence."
                    : "Borrower, sector and operating context are assembled for the lender view."}
              </span>
            </li>
            <li className={`valuation-prep-step credit-prep-step-${creditStepState("analysis")}`}>
              <strong>Coverage, security and debt capacity</strong>
              <span>AccountIQ calculates a proposed-facility EBITDA debt-service proxy, EBITDA interest cover, LVR, leverage, NTOA, downside sensitivity and proposed controls.</span>
            </li>
            <li className={`valuation-prep-step credit-prep-step-${creditStepState("delivery")}`}>
              <strong>Credit paper and PDF delivery</strong>
              <span>The finished pack shows risks, conditions precedent, recommendation, browser review and PDF delivery.</span>
            </li>
          </ol>

          <section className="valuation-pack-preview credit-pack-preview" aria-labelledby="credit-pack-preview-title">
            <div>
              <span className="eyebrow">{isDone ? "Credit paper ready" : "Credit paper being prepared"}</span>
              <h3 id="credit-pack-preview-title">A screening paper with a clear route to committee</h3>
              <p>
                The output is not a bank approval. It records what the uploaded evidence supports, what is missing,
                and what should be cleared before committee.
              </p>
            </div>
            <ul>
              <li>
                <strong>Credit case</strong>
                <span>Facility request, sources and uses, borrower context and repayment source.</span>
              </li>
              <li>
                <strong>Capacity analysis</strong>
                <span>Financial trend, coverage, security, LVR and balance-sheet debt capacity.</span>
              </li>
              <li>
                <strong>Decision controls</strong>
                <span>Proposed covenants, risks and mitigants, conditions precedent and recommendation.</span>
              </li>
            </ul>
          </section>
        </>
      ) : null}

      {currentStatus === "researching" ? (
        <p className="wizard-note">
          {isDemoReport
            ? "AccountIQ is preparing simulated market evidence and sample professional valuation assumptions for this demo journey."
            : isEvidenceReport
              ? "AccountIQ is retrieving the approved public sources and assembling the evidence trail without using a commercial AI provider."
            : "AccountIQ is gathering market evidence and professional valuation assumptions. This can take a little longer than standard reports."}
        </p>
      ) : null}


      {isFailed ? (
        <div className="wizard-failed">
          {isValuationReport ? (
            <>
              <strong>We kept this unfinished report out of delivery.</strong>
              <p>
                AccountIQ could not complete this valuation draft. Review the reason below
                before retrying.
              </p>
              <p>
                Your financial upload, answers, tailored follow-ups and earnings review are saved.
                You can review and correct your details using the same accounts, or retry
                unchanged inputs if the problem was temporary.
              </p>
              <p role="alert">{status?.error_message || "Report generation failed."}</p>
            </>
          ) : (
            <p>{status?.error_message || "Report generation failed."}</p>
          )}
          {onReviewDetails ? (
            <button type="button" className="button button-primary" onClick={onReviewDetails} disabled={reusingAccounts || retrying}>
              {reusingAccounts ? "Opening your details..." : "Review details using these accounts"}
            </button>
          ) : null}
          <button className="button button-secondary" onClick={retry} disabled={retrying || reusingAccounts}>
            {isValuationReport
              ? retrying
                ? "Retrying preparation..."
                : "Retry preparation"
              : retrying
                ? "Retrying..."
                : "Retry"}
          </button>
        </div>
      ) : null}
    </section>
  );
}
