import type { FinancialRow } from "@/components/wizard/financial-snapshot";

type SourceChoice = {
  id: string;
  statement: string;
  row_key: string;
  row_label: string;
  period: string;
  sources: Array<{
    document_id: number;
    filename: string;
    value: number;
    currency: string | null;
    source_page?: number;
  }>;
};

/**
 * Preview a selected source while the review is awaiting recalculation.
 * A line is identified by statement, key and period together.
 */
export function selectFinancialReviewSources(
  rows: FinancialRow[], conflicts: SourceChoice[], selections: Record<string, number>,
): FinancialRow[] {
  return rows.map((row) => {
    const conflict = conflicts.find((item) => item.statement === row.statement
      && item.row_key === row.row_key && item.period === row.period);
    const source = conflict && selections[conflict.id] !== undefined
      ? conflict.sources.find((item) => item.document_id === selections[conflict.id]) : undefined;
    if (!source || source.document_id === row.document_id) return row;
    // The conflict options do not supply the original caption or period label.
    // Do not carry those details, or a page number, over from a different file.
    return {
      document_id: source.document_id,
      source_filename: source.filename,
      statement: row.statement,
      row_key: row.row_key,
      row_label: conflict?.row_label ?? row.row_key,
      period: row.period,
      period_label: row.period,
      source_page: source.source_page,
      value: source.value,
      currency: source.currency,
    };
  });
}
