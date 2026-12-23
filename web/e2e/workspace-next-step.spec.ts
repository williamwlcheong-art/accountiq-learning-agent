import { expect, test } from "@playwright/test";
import { workspaceNextStep, type WorkspaceNextStepInput } from "../lib/workspace-next-step";

const empty: WorkspaceNextStepInput = {
  ready_document_count: 0, processing_document_count: 0, failed_document_count: 0,
  latest_report_id: null, latest_report_status: null,
};

test("workspace guidance chooses an action from the current business status", () => {
  const cases: [Partial<WorkspaceNextStepInput>, ReturnType<typeof workspaceNextStep>["action"]][] = [
    [{}, "statements"],
    [{ failed_document_count: 1 }, "statements"],
    [{ processing_document_count: 1 }, "wait"],
    [{ ready_document_count: 1, processing_document_count: 1 }, "review"],
    [{ ready_document_count: 1, saved_application_step: "review", latest_report_id: 1, latest_report_status: "done" }, "resume"],
    [{ ready_document_count: 1, latest_report_id: 1, latest_report_status: "done" }, "report"],
    [{ latest_report_id: 1, latest_report_status: "done", latest_report_delivery_status: "awaiting_review" }, "status"],
    [{ latest_report_id: 1, latest_report_status: "done", latest_report_purchase_status: "pending" }, "status"],
    [{ latest_report_id: 1, latest_report_status: "failed" }, "status"],
    [{ latest_report_id: 1, latest_report_status: "generating" }, "status"],
  ];
  for (const [fields, action] of cases) {
    const step = workspaceNextStep({ ...empty, ...fields });
    expect(step.action).toBe(action);
    expect(step.guidance.length).toBeGreaterThan(10);
  }
  expect(workspaceNextStep({ ...empty, failed_document_count: 1 }).guidance).toContain("file history");
});
