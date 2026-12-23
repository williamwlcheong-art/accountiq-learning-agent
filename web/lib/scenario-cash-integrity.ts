/** Reject saved results that treat an unfunded cash deficit as net debt. */
export function hasConsistentNetDebtAfterCashShortfall(projections: unknown[]): boolean {
  let unfundedCashSeen = false;
  return projections.every((item) => {
    if (!item || typeof item !== "object") return false;
    const projection = item as Record<string, unknown>;
    if (typeof projection.closing_cash !== "number" || !Number.isFinite(projection.closing_cash)) return false;
    unfundedCashSeen ||= projection.closing_cash < 0;
    return !unfundedCashSeen || (projection.net_debt === null && projection.closing_net_debt_to_ebitda === null);
  });
}
