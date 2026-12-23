export type SelfReviewMode = "public" | "workspace";
export type SelfReviewRole = "owner" | "adviser" | "other";
export type SelfReviewCode = "O1" | "O2" | "A1" | "A2" | "X1" | "X2";
type Response = "clear" | "somewhat" | "unclear";
type Issue = "navigation" | "terminology" | "numbers" | "information" | "error" | "other";

export const selfReviewTasks = {
  public: ["service", "valuation", "credit", "next"],
  workspace: ["workspace", "source", "analysis", "scenario", "report", "switch"],
} as const;

export const selfReviewTaskLabels: Record<string, string> = {
  service: "Understand the service", valuation: "Interpret the valuation sample",
  credit: "Interpret the credit sample", next: "Identify the next step",
  workspace: "Set up the workspace", source: "Review the statement",
  analysis: "Understand the financial figures", scenario: "Explore a forecast",
  report: "Find a report and its status", switch: "Switch businesses",
};

export type SelfReview = {
  version: 1;
  type: "self-reported usability";
  role: SelfReviewRole;
  mode: SelfReviewMode;
  responses: Record<string, Response>;
  issues: Record<string, Issue>;
};
export type AssignedSelfReview = { code: SelfReviewCode; review: SelfReview };

function object(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

export function parseSelfReview(value: unknown): SelfReview {
  if (!object(value) || Object.keys(value).some((key) => !["version", "type", "role", "mode", "responses", "issues"].includes(key))
    || value.version !== 1 || value.type !== "self-reported usability"
    || !["owner", "adviser", "other"].includes(String(value.role))
    || !["public", "workspace"].includes(String(value.mode))
    || typeof value.role !== "string" || typeof value.mode !== "string"
    || !object(value.responses) || !object(value.issues)) {
    throw new Error("Choose a valid self-guided review JSON file.");
  }
  const role = value.role as SelfReviewRole;
  const mode = value.mode as SelfReviewMode;
  const tasks = selfReviewTasks[mode].filter((task) => task !== "switch" || role === "adviser");
  const responses: Record<string, Response> = {};
  const issues: Record<string, Issue> = {};
  if (Object.keys(value.responses).some((key) => !tasks.some((task) => task === key))
    || Object.keys(value.issues).some((key) => !tasks.some((task) => task === key))) {
    throw new Error("The review contains an unexpected task.");
  }
  for (const task of tasks) {
    const response = value.responses[task];
    if (typeof response !== "string" || !["clear", "somewhat", "unclear"].includes(response)) {
      throw new Error("The review must include a response for every task.");
    }
    responses[task] = response as Response;
    const issue = value.issues[task];
    if (response === "clear") {
      if (issue !== undefined) throw new Error("A clear response cannot include an issue.");
    } else {
      if (typeof issue !== "string" || !["navigation", "terminology", "numbers", "information", "error", "other"].includes(issue)) {
        throw new Error("Each difficult response needs a supported reason.");
      }
      issues[task] = issue as Issue;
    }
  }
  return { version: 1, type: "self-reported usability", role, mode, responses, issues };
}

export function selfReviewCodes(role: SelfReviewRole): SelfReviewCode[] {
  return role === "owner" ? ["O1", "O2"] : role === "adviser" ? ["A1", "A2"] : ["X1", "X2"];
}

// Rebuild imported collections from validated records. Summary figures in a
// downloaded file are never used as the source of truth.
export function parseSelfReviewCollection(value: unknown): AssignedSelfReview[] {
  if (!object(value) || value.version !== 1 || value.type !== "self-reported usability summary"
    || !Array.isArray(value.records) || value.records.length > 12) {
    throw new Error("Choose a saved collection containing its anonymous review records.");
  }
  const records: AssignedSelfReview[] = [];
  for (const item of value.records as unknown[]) {
    if (!object(item) || typeof item.code !== "string") throw new Error("The collection contains an invalid participant code.");
    const review = parseSelfReview(item.review);
    const code = item.code as SelfReviewCode;
    if (!selfReviewCodes(review.role).includes(code)) throw new Error("A participant code does not match the review's role.");
    if (records.some((record) => record.code === code && record.review.mode === review.mode)) {
      throw new Error("The collection repeats a participant and review area.");
    }
    records.push({ code, review });
  }
  return records;
}

export function summarizeSelfReviews(records: AssignedSelfReview[]) {
  return (["public", "workspace"] as const).map((mode) => {
    const selected = records.filter((item) => item.review.mode === mode);
    const roles = Object.fromEntries((["owner", "adviser", "other"] as const).map((role) =>
      [role, selected.filter(({ review }) => review.role === role).length]));
    return { mode, count: selected.length, roles, tasks: selfReviewTasks[mode].map((task) => {
      const responses = selected.flatMap(({ review }) => review.responses[task] ? [review.responses[task]] : []);
      const reasons: Record<string, number> = {};
      for (const { review } of selected) {
        const issue = review.issues[task];
        if (issue) reasons[issue] = (reasons[issue] ?? 0) + 1;
      }
      const byRole = Object.fromEntries((["owner", "adviser", "other"] as const).map((role) => [
        role, selected.filter(({ review }) => review.role === role && Boolean(review.responses[task])).length,
      ]));
      return { task, count: responses.length, byRole, clear: responses.filter((r) => r === "clear").length,
        somewhat: responses.filter((r) => r === "somewhat").length,
        unclear: responses.filter((r) => r === "unclear").length, reasons };
    }) };
  });
}
