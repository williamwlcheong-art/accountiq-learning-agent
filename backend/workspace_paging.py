"""Account-scoped, bounded workspace summaries for the adviser portfolio."""
from __future__ import annotations

from typing import Literal

WorkspaceFilter = Literal["all", "attention", "processing", "saved"]
WorkspaceSort = Literal["recent", "name"]

_SUMMARY = """
WITH document_summary AS (
    SELECT company_id, COUNT(*) AS document_count,
           SUM(extraction_status='done') AS ready_document_count,
           SUM(extraction_status IN ('pending', 'processing')) AS processing_document_count,
           SUM(extraction_status='failed') AS failed_document_count,
           MAX(created_at) AS latest_upload_at
    FROM documents WHERE user_id=:user_id GROUP BY company_id
), report_summary AS (
    SELECT company_id, COUNT(*) AS report_count, MAX(id) AS latest_id,
           SUM(status IN ('queued', 'researching', 'generating', 'pending')) AS processing_report_count
    FROM reports WHERE user_id=:user_id GROUP BY company_id
), base AS (
    SELECT c.id AS company_id, c.name AS business_name, c.exchange, c.sector, c.country,
           c.created_at, COALESCE(ds.document_count, 0) AS document_count,
           COALESCE(ds.ready_document_count, 0) AS ready_document_count,
           COALESCE(ds.processing_document_count, 0) AS processing_document_count,
           COALESCE(ds.failed_document_count, 0) AS failed_document_count, ds.latest_upload_at,
           COALESCE(rs.report_count, 0) AS report_count,
           COALESCE(rs.processing_report_count, 0) AS processing_report_count, r.id AS latest_report_id,
           r.report_type AS latest_report_type, r.status AS latest_report_status,
           r.created_at AS latest_report_at,
           (SELECT p.status FROM purchases p WHERE p.report_id=r.id AND p.user_id=c.user_id
            ORDER BY p.id DESC LIMIT 1) AS latest_report_purchase_status,
           CASE WHEN json_valid(d.content) THEN
               CASE WHEN json_extract(d.content, '$.company_id')=c.id
                     AND json_extract(d.content, '$.step') <> 'status'
                    THEN json_extract(d.content, '$.step') END END AS saved_application_step,
           CASE WHEN json_valid(d.content) THEN
               CASE WHEN json_extract(d.content, '$.company_id')=c.id
                     AND json_extract(d.content, '$.step') <> 'status'
                    THEN d.updated_at END END AS saved_application_updated_at
    FROM companies c
    LEFT JOIN document_summary ds ON ds.company_id=c.id
    LEFT JOIN report_summary rs ON rs.company_id=c.id
    LEFT JOIN reports r ON r.id=rs.latest_id AND r.user_id=c.user_id
    LEFT JOIN wizard_draft_items d ON d.user_id=c.user_id AND d.draft_key='company:' || c.id
    WHERE c.user_id=:user_id
), enriched AS (
    SELECT *,
           COUNT(*) OVER (PARTITION BY accountiq_casefold(trim(business_name))) AS name_count,
           MAX(COALESCE(created_at, ''), COALESCE(latest_upload_at, ''),
               COALESCE(latest_report_at, ''), COALESCE(saved_application_updated_at, '')) AS latest_activity_at,
           (processing_document_count > 0 OR processing_report_count > 0) AS is_processing,
           (failed_document_count > 0 OR COALESCE(latest_report_status, '') IN ('failed', 'payment_failed')
            OR COALESCE(latest_report_purchase_status, '') IN ('failed', 'expired')) AS needs_attention
    FROM base
), filtered AS (
    SELECT * FROM enriched
    WHERE (:search='' OR instr(accountiq_casefold(COALESCE(business_name, '')), :search)>0
           OR instr(accountiq_casefold(COALESCE(sector, '')), :search)>0
           OR instr(accountiq_casefold(COALESCE(country, '')), :search)>0)
      AND (:activity='all' OR (:activity='attention' AND needs_attention)
           OR (:activity='processing' AND is_processing)
           OR (:activity='saved' AND saved_application_step IS NOT NULL))
)
"""


async def workspace_page(db, user_id: int, *, size: int, offset: int, search: str,
                         activity: WorkspaceFilter, sort: WorkspaceSort):
    await db.create_function("accountiq_casefold", 1, lambda value: value.casefold(), deterministic=True)
    params = {"user_id": user_id, "search": search.strip().casefold(), "activity": activity,
              "size": size, "offset": offset}
    async with db.execute(_SUMMARY + """
        SELECT (SELECT COUNT(*) FROM enriched) AS total,
               (SELECT COUNT(*) FROM filtered) AS matching,
               COALESCE((SELECT MAX(is_processing) FROM enriched), 0) AS processing
    """, params) as cur:
        counts = dict(await cur.fetchone())
    order = ("accountiq_casefold(business_name), company_id" if sort == "name"
             else "latest_activity_at DESC, accountiq_casefold(business_name), company_id")
    async with db.execute(_SUMMARY + f"SELECT * FROM filtered ORDER BY {order} LIMIT :size OFFSET :offset", params) as cur:
        rows = [dict(row) for row in await cur.fetchall()]
    for row in rows:
        row.pop("is_processing")
        row.pop("needs_attention")
    return rows, counts
