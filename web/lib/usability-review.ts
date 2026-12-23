// Local facilitator records. No network requests or browser storage are used.
export const REVIEW_TASKS = {
  public: [
    ["service", "Understand the service"],
    ["examples", "Find and identify the examples"],
    ["valuation", "Interpret the valuation"],
    ["credit", "Interpret the credit screen"],
    ["next", "Decide what to do next"],
  ],
  workspace: [
    ["workspace", "Create a test account and business"],
    ["source", "Upload and review the statement"],
    ["analysis", "Understand the financial picture"],
    ["scenario", "Try the editable scenario"],
    ["report", "Find the report and its status"],
    ["switch", "Switch businesses (advisers only)"],
  ],
} as const;

export type ReviewMode = keyof typeof REVIEW_TASKS;
export type ReviewCode = "O1" | "O2" | "A1" | "A2";
export type Outcome = "unaided" | "assisted" | "not completed";
export type TaskObservation = {
  task: string;
  outcome: Outcome;
  minutes: number;
  confidence: number;
  severity: number;
  note: string;
};
export type ReviewRecord = {
  version: 1;
  code: ReviewCode;
  mode: ReviewMode;
  date: string;
  device: "desktop" | "mobile";
  consent: true;
  observations: TaskObservation[];
};

export const TASK_PROMPTS: Record<string, string> = {
  service: "Tell me what you think AccountIQ offers, who it is for, and how price and timing would be agreed.",
  examples: "Find an example report. What do you understand about the business and figures?",
  valuation: "Explain the main value figures and what you would check before discussing them.",
  credit: "Does the credit example tell a borrower that a bank will lend more? What else would you need to know?",
  next: "What would you do next to discuss an engagement? What information would you share now, and how?",
  workspace: "Show me how you would set up a workspace for this fictional business. What do you expect to happen?",
  source: "Add the supplied fictional statement pack. What would you check before accepting the figures?",
  analysis: "Show me where you would look for cash, debt and the short-term financial position. What would you verify?",
  scenario: "What would you change to see weaker trading? What changed in the forecast, and what would you check?",
  report: "How would you find a valuation draft? What does its status tell you about whether it can be relied on?",
  switch: "Switch between the two fictional businesses. How would you check which statements and report you are viewing?",
};

export function reviewTasks(mode: ReviewMode, code: ReviewCode) {
  return REVIEW_TASKS[mode].filter(([key]) => key !== "switch" || code.startsWith("A"));
}

function object(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function onlyKeys(value: Record<string, unknown>, keys: string[]) {
  return Object.keys(value).every((key) => keys.includes(key));
}

// Treat imported files as untrusted. Rebuild the record from allowed fields.
export function parseReviewRecord(value: unknown): ReviewRecord {
  if (!object(value) || !onlyKeys(value, ["version", "code", "mode", "date", "device", "consent", "observations"]) ||
      value.version !== 1 || typeof value.code !== "string" || !["O1", "O2", "A1", "A2"].includes(value.code) ||
      typeof value.mode !== "string" || !["public", "workspace"].includes(value.mode) || value.consent !== true ||
      typeof value.device !== "string" || !["desktop", "mobile"].includes(value.device) ||
      typeof value.date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value.date) ||
      !Number.isFinite(Date.parse(value.date)) || new Date(value.date).toISOString().slice(0, 10) !== value.date ||
      !Array.isArray(value.observations)) {
    throw new Error("This file is not a valid anonymous session record.");
  }
  const code = value.code as ReviewCode;
  const mode = value.mode as ReviewMode;
  const tasks = reviewTasks(mode, code);
  const observations = value.observations;
  if (observations.length !== tasks.length) throw new Error("The session must contain every applicable task.");
  const clean = tasks.map(([task]) => {
    const matches = observations.filter((item: unknown) => object(item) && item.task === task);
    const item: unknown = matches[0];
    if (matches.length !== 1 || !object(item) ||
        !onlyKeys(item, ["task", "outcome", "minutes", "confidence", "severity", "note"]) ||
        typeof item.outcome !== "string" || !["unaided", "assisted", "not completed"].includes(item.outcome) ||
        typeof item.minutes !== "number" || !Number.isFinite(item.minutes) || item.minutes < 0 || item.minutes > 180 ||
        typeof item.confidence !== "number" || !Number.isInteger(item.confidence) || item.confidence < 1 || item.confidence > 5 ||
        typeof item.severity !== "number" || !Number.isInteger(item.severity) || item.severity < 0 || item.severity > 3 ||
        typeof item.note !== "string" || item.note.length > 500) {
      throw new Error("A task has missing or invalid observation fields.");
    }
    return { task, outcome: item.outcome as Outcome, minutes: item.minutes,
      confidence: item.confidence, severity: item.severity, note: item.note.trim() };
  });
  return { version: 1, code, mode, date: value.date, device: value.device as ReviewRecord["device"], consent: true, observations: clean };
}

export function reviewSummary(records: ReviewRecord[], mode: ReviewMode) {
  const selected = records.filter((record) => record.mode === mode);
  return REVIEW_TASKS[mode].map(([task, label]) => {
    const observations = selected.flatMap((record) => record.observations.filter((item) => item.task === task));
    const critical = observations.filter((item) => item.severity === 3).length;
    const material = observations.filter((item) => item.severity === 2).length;
    return {
      task, label, count: observations.length,
      unaided: observations.filter((item) => item.outcome === "unaided").length,
      assisted: observations.filter((item) => item.outcome === "assisted").length,
      incomplete: observations.filter((item) => item.outcome === "not completed").length,
      critical, material,
      averageConfidence: observations.reduce((sum, item) => sum + item.confidence, 0) / observations.length,
      averageMinutes: observations.reduce((sum, item) => sum + item.minutes, 0) / observations.length,
      action: critical ? "Stop and retest" : material >= 2 ? "Revise and retest" : material ? "Review issue" : "No threshold triggered",
    };
  }).filter((row) => row.count > 0);
}

export function reviewCoverage(records: ReviewRecord[], mode: ReviewMode) {
  const selected = records.filter((record) => record.mode === mode);
  const codes = new Set(selected.map((record) => record.code));
  return {
    records: selected.length,
    owners: [...codes].filter((code) => code.startsWith("O")).length,
    advisers: [...codes].filter((code) => code.startsWith("A")).length,
    desktop: selected.filter((record) => record.device === "desktop").length,
    mobile: selected.filter((record) => record.device === "mobile").length,
  };
}

// Coverage describes the protocol records supplied by the facilitator. It
// cannot establish participant independence or approve a product release.
export function reviewProtocolAudit(records: ReviewRecord[]) {
  const codes: ReviewCode[] = ["O1", "O2", "A1", "A2"];
  return (["public", "workspace"] as const).map((mode) => {
    const selected = records.filter((record) => record.mode === mode);
    const duplicateCodes = codes.filter((code) => selected.filter((record) => record.code === code).length > 1);
    const unique = selected.filter((record) => !duplicateCodes.includes(record.code));
    const tasks = REVIEW_TASKS[mode].map(([task, label]) => {
      const expected = codes.filter((code) => task !== "switch" || code.startsWith("A"));
      const observed = unique.flatMap((record) => record.observations
        .filter((item) => item.task === task).map((item) => ({ code: record.code, ...item })));
      const missingCodes = expected.filter((code) => !observed.some((item) => item.code === code));
      const criticalCodes = observed.filter((item) => item.severity === 3).map((item) => item.code);
      const materialCodes = observed.filter((item) => item.severity === 2).map((item) => item.code);
      const incompleteCodes = observed.filter((item) => item.outcome === "not completed").map((item) => item.code);
      const assistedOrLowConfidenceCodes = observed.filter((item) => item.outcome === "assisted" || item.confidence <= 2)
        .map((item) => item.code);
      const action = criticalCodes.length ? "Resolve and retest with a fresh participant"
        : materialCodes.length >= 2 ? "Revise and retest"
          : materialCodes.length || incompleteCodes.length || assistedOrLowConfidenceCodes.length ? "Review observations"
            : "No safety follow-up recorded";
      return { task, label, missingCodes, criticalCodes, materialCodes, incompleteCodes, assistedOrLowConfidenceCodes, action };
    });
    const desktopOwners = unique.filter((record) => record.code.startsWith("O") && record.device === "desktop").length;
    const mobileSessions = unique.filter((record) => record.device === "mobile").length;
    // The public protocol asks for desktop owner checks and at least one
    // mobile participant. The workspace addendum sets no device minimum.
    const deviceGaps = mode === "public" ? [
      ...(desktopOwners < 2 ? ["Record desktop checks with both owners."] : []),
      ...(mobileSessions < 1 ? ["Record a mobile check with at least one participant."] : []),
    ] : [];
    const hasFollowUp = tasks.some((task) => task.criticalCodes.length || task.materialCodes.length
      || task.incompleteCodes.length || task.assistedOrLowConfidenceCodes.length);
    const missing = duplicateCodes.length > 0 || deviceGaps.length > 0 || tasks.some((task) => task.missingCodes.length);
    return { mode, status: missing || hasFollowUp ? "review_needed" : "coverage_recorded",
      duplicateCodes, desktopOwners, mobileSessions, deviceGaps, tasks };
  });
}

// The action plan contains only structured, anonymous observations. Free-text
// notes stay in the individual records and are deliberately excluded.
export function reviewActionPlan(records: ReviewRecord[]) {
  const actions = (["public", "workspace"] as const).flatMap((mode) =>
    reviewSummary(records, mode).flatMap((row) => {
      const observations = records.filter((record) => record.mode === mode).flatMap((record) =>
        record.observations.filter((item) => item.task === row.task).map((item) => ({ code: record.code, ...item })));
      const flagged = observations.filter((item) => item.severity >= 2 || item.outcome !== "unaided" || item.confidence <= 2);
      if (!flagged.length) return [];
      const priority = row.critical ? "Retest before release" : row.material >= 2 ? "Revise and retest" : "Investigate";
      return [{ mode, task: row.task, label: row.label, priority,
        sessionCodes: flagged.map((item) => item.code),
        nextAction: row.critical ? "Resolve the critical issue and run a fresh task test."
          : row.material >= 2 ? "Revise the affected experience and retest the task."
            : "Review the observations and decide whether a change or follow-up test is needed.",
      }];
    }));
  const order: Record<string, number> = { "Retest before release": 0, "Revise and retest": 1, Investigate: 2 };
  return actions.sort((a, b) => order[a.priority] - order[b.priority]);
}
