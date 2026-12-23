"""Reuse recent, source-backed company website facts after a retrieval outage."""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse


WEBSITE_EVIDENCE_MAX_AGE_DAYS = 30


def _website_host(url: object) -> str:
    try:
        host = (urlparse(str(url or "")).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def _retrieved_at(value: object) -> datetime | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def reuse_recent_company_website_evidence(
    brief: dict,
    requested_website: str,
    previous_briefs: list[dict],
    *,
    now: datetime | None = None,
    max_age_days: int = WEBSITE_EVIDENCE_MAX_AGE_DAYS,
) -> dict:
    """Reuse prior company-site passages only when current retrieval has no facts.

    Evidence is scoped to the requested hostname and supplied prior briefs. The
    caller must load those briefs from completed reports belonging to the same
    authenticated user and company. Original source and retrieval timestamps are
    preserved; this function never makes cached evidence appear newly retrieved.
    """
    result = copy.deepcopy(brief) if isinstance(brief, dict) else {}
    wanted_host = _website_host(requested_website)
    if not wanted_host:
        return result

    current_sources = [
        item for item in result.get("evidence_sources", []) if isinstance(item, dict)
    ]
    current_site_source = next(
        (
            item for item in current_sources
            if _website_host(item.get("url")) == wanted_host
            and "website" in str(item.get("source_type") or "").lower()
        ),
        None,
    )
    current_facts = [
        item for item in result.get("client_background", [])
        if isinstance(item, dict) and _website_host(item.get("source_url")) == wanted_host
    ]
    if current_facts or (current_site_source and current_site_source.get("status") == "retrieved"):
        return result

    now_utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    earliest = now_utc - timedelta(days=max(0, max_age_days))
    candidates: list[tuple[datetime, dict, list[dict]]] = []
    for previous in previous_briefs:
        if not isinstance(previous, dict):
            continue
        for source in previous.get("evidence_sources", []) or []:
            if not isinstance(source, dict):
                continue
            source_time = _retrieved_at(source.get("retrieved_at"))
            if (
                _website_host(source.get("url")) != wanted_host
                or "website" not in str(source.get("source_type") or "").lower()
                or source.get("status") != "retrieved"
                or source_time is None
                or source_time < earliest
                or source_time > now_utc
                or not str(source.get("excerpt") or "").strip()
            ):
                continue
            facts = [
                fact for fact in previous.get("client_background", []) or []
                if isinstance(fact, dict)
                and _website_host(fact.get("source_url")) == wanted_host
                and str(fact.get("text") or "").strip()
                and str(fact.get("source_text") or "").strip()
                and _retrieved_at(fact.get("retrieved_at")) is not None
                and earliest <= _retrieved_at(fact.get("retrieved_at")) <= now_utc
            ]
            if facts:
                candidates.append((source_time, source, facts))

    if not candidates:
        return result
    source_time, source, facts = max(candidates, key=lambda item: item[0])
    reused_source = copy.deepcopy(source)
    reused_source["cache_reused"] = True
    result["evidence_sources"] = [
        item for item in current_sources if _website_host(item.get("url")) != wanted_host
    ] + [reused_source]
    result["sources"] = list(dict.fromkeys([
        *(str(url) for url in result.get("sources", []) or [] if str(url).strip()),
        str(reused_source.get("url")),
    ]))

    combined_facts = [
        item for item in result.get("client_background", []) or []
        if isinstance(item, dict) and _website_host(item.get("source_url")) != wanted_host
    ]
    seen = {(item.get("topic"), item.get("text")) for item in combined_facts}
    for fact in facts:
        identity = (fact.get("topic"), fact.get("text"))
        if identity not in seen:
            combined_facts.append(copy.deepcopy(fact))
            seen.add(identity)
    result["client_background"] = combined_facts
    result["company_summary"] = "\n\n".join(
        f"{fact.get('text')} Source: {fact.get('source_url')}"
        for fact in combined_facts if fact.get("source_url") == reused_source.get("url")
    )

    retrieval_date = source_time.date().isoformat()
    note = (
        "The company website could not be retrieved for this report run. "
        f"The company background reuses source-backed website passages last retrieved on {retrieval_date}; "
        "confirm that the information remains current before relying on it."
    )
    limitations = []
    for item in result.get("limitations", []) or []:
        text = str(item)
        lowered = text.lower()
        if "none of the supplied public urls could be retrieved" in lowered:
            continue
        if "no website facts are used in the report" in lowered:
            continue
        limitations.append(text)
    if note not in limitations:
        limitations.append(note)
    result["limitations"] = limitations
    result["client_background_reuse"] = {
        "used": True,
        "source_url": reused_source.get("url"),
        "original_retrieved_at": reused_source.get("retrieved_at"),
        "reused_at": now_utc.isoformat(),
        "max_age_days": max_age_days,
    }
    return result
