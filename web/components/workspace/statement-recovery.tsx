"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api-client";

type Recovery = {
  filename: string;
  company_id: number;
  extraction_status: string;
  restorable_values: Array<{ row_id: number; label: string; period: string; value: number; original_value: number; currency: string | null; unit: string | null; source_page: number | null }>;
};

export function StatementRecovery({ documentId }: { documentId: number }) {
  const [data, setData] = useState<Recovery | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const load = useCallback(async () => {
    try {
      setData(await apiFetch<Recovery>(`/wizard/document/${documentId}/line-items`));
      setError("");
    } catch {
      setError("This statement could not be opened. Check your access and try again.");
    } finally { setBusy(false); }
  }, [documentId]);
  useEffect(() => { void Promise.resolve().then(load); }, [load]);

  async function restore(rowId: number) {
    setBusy(true);
    try {
      await apiFetch(`/wizard/document/${documentId}/value-review/${rowId}`, { method: "DELETE" });
      await load();
    } catch {
      setError("The amount could not be restored. Refresh the statement and try again.");
      setBusy(false);
    }
  }

  return <section className="panel">
    <h1>Statement recovery</h1>
    {error && <p role="alert" className="alert alert-error">{error}</p>}
    {data && (data.extraction_status !== "failed" ? <p>This statement is no longer marked as failed.</p> : <>
      <h2>{data.filename}</h2>
      <p>Restore reviewed amounts before retrying extraction. The amounts below use the calculation sign convention. Check the original statement if you need to confirm a figure.</p>
      {data.restorable_values.map((row) => <div key={row.row_id}>
        <p>{row.label} · {row.period} · Reviewed {row.value.toLocaleString("en-NZ")} · Restored {row.original_value.toLocaleString("en-NZ")} · {row.currency || "Currency unknown"} · {row.unit || "Unit unknown"}</p>
        <p><a href={`/api/backend/wizard/document/${documentId}/source${row.source_page ? `#page=${row.source_page}` : ""}`} target="_blank" rel="noreferrer">{row.source_page ? `Open source page ${row.source_page}` : "Open original statement"}</a></p>
        <button className="button button-secondary" disabled={busy} onClick={() => void restore(row.row_id)}>Restore extracted amount</button>
      </div>)}
      {!data.restorable_values.length && <>
        <p>No reviewed amounts remain. Upload the original statement again to retry extraction.</p>
        <Link className="button button-primary" href={`/wizard?company_id=${data.company_id}&add_statements=true`}>Open statement upload</Link>
      </>}
    </>)}
    <button className="button button-secondary" disabled={busy} onClick={() => { setBusy(true); void load(); }}>Refresh recovery status</button>
  </section>;
}
