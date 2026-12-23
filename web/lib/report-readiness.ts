const READINESS_ISSUE_LABELS: Record<string, string> = {
  revenue: "revenue",
  "EBITDA or profit": "an earnings figure such as EBITDA or operating profit",
  "EBITDA basis": "a reported EBITDA figure or enough same-period profit, finance-cost and depreciation detail to calculate it safely",
  "same-period revenue and EBITDA": "revenue and EBITDA from the same financial period",
  "same-period revenue and earnings": "revenue and earnings from the same financial period",
  "annual P&L basis": "P&L figures that cover a full financial year",
  "annual P&L period confirmation": "confirmation that date-only P&L figures cover a full financial year",
  "one NZD reporting currency": "statements translated into NZD",
  "one consistent reporting currency": "statements translated into NZD",
  "a balance sheet": "a balance sheet",
  "usable balance-sheet lines": "usable balance-sheet figures",
};

export function describeReadinessIssues(issues: readonly string[]) {
  return issues.map((issue) => READINESS_ISSUE_LABELS[issue] ?? issue.toLowerCase()).join(", ");
}

export function readinessIssueGuidance(issues: readonly string[]) {
  if (issues.includes("same-period revenue and earnings")) {
    return {
      title: "Match revenue and earnings for the credit paper",
      summary: "The available revenue and earnings figures cover different financial periods. Credit margins and repayment analysis need a matching annual period.",
      nextStep: "Select the revenue and earnings lines for the same full financial year in source review, or upload the missing annual statement.",
    };
  }
  if (issues.includes("EBITDA basis")) {
    return {
      title: "What resolves the EBITDA gap",
      summary: "A line called “profit before depreciation” is not necessarily EBITDA. It can include interest income or borrowing costs, so AccountIQ does not use that subtotal as EBITDA by itself.",
      nextStep: "Use an EBITDA figure shown in the accounts, or upload/select the same-year statement pages or supporting schedule that separately shows operating profit, depreciation and amortisation, finance costs, and any interest income. If the bridge starts from after-tax profit, the tax line must identify an expense or benefit. AccountIQ will not fill missing lines with zero.",
    };
  }

  if (issues.includes("same-period revenue and EBITDA")) {
    return {
      title: "Match the reporting years",
      summary: "The valuation model needs revenue and EBITDA from the same financial year. It cannot combine one year's revenue with another year's EBITDA.",
      nextStep: "In source review, select both figures from accounts covering the same full financial year, or upload the missing year. Do not mix interim figures with annual accounts or use different reporting cutoffs.",
    };
  }

  if (issues.includes("annual P&L basis")) {
    return {
      title: "Use a full-year profit and loss statement",
      summary: "Quarterly, monthly and year-to-date profit and loss figures are not extended to a full year because that could misstate the business's sustainable earnings.",
      nextStep: "Upload a complete 12-month profit and loss statement with its start and end dates, or select a clearly labelled annual statement. AccountIQ will not multiply interim figures to fill the year.",
    };
  }

  return null;
}
