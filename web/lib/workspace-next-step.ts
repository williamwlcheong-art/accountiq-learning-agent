export type WorkspaceNextStepInput = {
  ready_document_count: number;
  processing_document_count: number;
  failed_document_count: number;
  latest_report_id: number | null;
  latest_report_status: string | null;
  latest_report_purchase_status?: string | null;
  latest_report_delivery_status?: string | null;
  saved_application_step?: string;
};

export function workspaceNextStep(business: WorkspaceNextStepInput): {
  action: "resume" | "statements" | "review" | "report" | "status" | "wait";
  guidance: string;
} {
  if (business.saved_application_step && business.ready_document_count > 0) {
    return { action: "resume", guidance: "Resume your saved application to continue reviewing the statements and report details." };
  }
  if (business.latest_report_id !== null) {
    const status = business.latest_report_status;
    const purchase = business.latest_report_purchase_status;
    if (status === "done" && business.latest_report_delivery_status !== "awaiting_review"
      && !["pending", "failed", "expired"].includes(purchase ?? "")) {
      return { action: "report", guidance: "Open the latest report to review its findings, assumptions and limitations." };
    }
    if (status || business.latest_report_delivery_status === "awaiting_review" || purchase) {
      return { action: "status", guidance: "View the latest report status for its current stage and any required review." };
    }
  }
  if (business.ready_document_count > 0) {
    return { action: "review", guidance: "Use the completed statements to check the extracted figures and prepare a report. Only completed files are included." };
  }
  if (business.processing_document_count > 0) {
    return { action: "wait", guidance: "Statements are still being read. This page refreshes when processing finishes." };
  }
  return { action: "statements", guidance: business.failed_document_count > 0
    ? "A statement needs attention. Check the file history, then add a readable copy if needed."
    : "Add financial statements to start reviewing figures for this business." };
}
