"""Conservative cover and financial-statement entity checks for uploads."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone


_LEGAL_SUFFIX = re.compile(
    r"(?:\b(?:limited|ltd|incorporated|inc|llc|lp|trust)\b\.?|\bl\.l\.c\.?|\bl\.p\.?)",
    re.IGNORECASE,
)
_NON_ENTITY_PREFIX = re.compile(
    r"^(?:(?:prepared\s+by|audited\s+by|auditor|accountant|accountants|"
    r"chartered\s+accountants|registered\s+office)\b)[:\s-]*",
    re.IGNORECASE,
)
_DOCUMENT_PREFIX = re.compile(
    r"^(?:(?:20\d{2}\s+)?(?:annual\s+)?(?:financial\s+statements?|annual\s+accounts?|"
    r"accounts?|annual\s+report|statement\s+of\s+financial\s+position)\s+"
    r"(?:for|of)\s+)",
    re.IGNORECASE,
)
_LEGAL_SUFFIX_TOKENS = {"limited", "ltd", "incorporated", "inc", "llc", "trust"}
_FINANCIAL_STATEMENT_TITLE = re.compile(
    r"\b(?:(?:(?:consolidated|group|company)\s+)?statement\s+of\s+"
    r"(?:comprehensive\s+income|financial\s+position|cash\s+flows?|"
    r"changes\s+in\s+equity|profit\s+or\s+loss)|"
    r"(?:consolidated\s+)?balance\s+sheet|"
    r"(?:profit\s+and\s+loss|income)\s+statement)\b",
    re.IGNORECASE,
)
_AUDITOR_REPORT_TITLE = re.compile(
    r"\bindependent\s+auditor\b|\bauditors?'s?\s+report\b",
    re.IGNORECASE,
)


def normalise_entity_name(name: object) -> str:
    """Compare names without punctuation, case, ampersands or common legal suffixes."""
    text = str(name or "").casefold().replace("&", " and ")
    tokens = re.sub(r"[^a-z0-9]+", " ", text).split()
    while tokens:
        if tokens[-1] in _LEGAL_SUFFIX_TOKENS:
            tokens.pop()
        elif len(tokens) >= 3 and tokens[-3:] == ["l", "l", "c"]:
            del tokens[-3:]
        elif len(tokens) >= 2 and tokens[-2:] == ["l", "p"]:
            del tokens[-2:]
        else:
            break
    return " ".join(tokens)


def _entity_candidate(line: object) -> str | None:
    """Extract one visible legal-name candidate from a source line."""
    normalized_line = " ".join(str(line or "").strip().split()).strip("|:;,.—–- ")
    if not normalized_line or _NON_ENTITY_PREFIX.match(normalized_line):
        return None
    suffix = _LEGAL_SUFFIX.search(normalized_line)
    if not suffix:
        return None
    candidate = normalized_line[:suffix.end()].strip("|:;,.—–- ")
    candidate = _DOCUMENT_PREFIX.sub("", candidate).strip()
    if len(candidate) < 3 or len(candidate) > 160:
        return None
    # A legal suffix inside narrative prose is not a printed entity name.
    # Column-extracted annual reports often contain sentences ending in
    # ordinary words such as “limited”.
    if re.search(r"[,;!?]|\b(?:was|were|is|are|has|have|had|will|would)\b", candidate, re.I) or re.match(
        r"^(?:of|to|we|the shareholders of)\b", candidate, re.I
    ):
        return None
    normalized_candidate = normalise_entity_name(candidate)
    # A visible legal suffix can identify a legitimate one-word company
    # (for example, "Comvita Limited"). Keep rejecting suffix-only or
    # one-character candidates, which are too weak to be useful.
    if len(normalized_candidate) < 2:
        return None
    return candidate


def _detect_document_entity(source_pages: object) -> tuple[str, int] | None:
    """Return a legal-name candidate and PDF page from a cover or statement page.

    Cover-page checks preserve the original fast path. If a cover has no
    explicit legal name, only a name printed close to a formal financial
    statement heading is considered. Auditor reports and later note references
    are not identity evidence by themselves.
    """
    if not isinstance(source_pages, list) or not source_pages:
        return None
    first_page = str(source_pages[0] or "")
    for raw_line in first_page.splitlines()[:20]:
        candidate = _entity_candidate(raw_line)
        if candidate:
            return candidate, 1

    for page_number, raw_page in enumerate(source_pages[1:], start=2):
        page = str(raw_page or "")
        if not page.strip() or _AUDITOR_REPORT_TITLE.search(page):
            continue
        lines = page.splitlines()
        title_lines = {
            index
            for index, line in enumerate(lines)
            if _FINANCIAL_STATEMENT_TITLE.search(line)
        }
        # Titles sometimes wrap after "statement of" in OCR or PDF text.
        title_lines.update(
            index
            for index in range(max(0, len(lines) - 1))
            if _FINANCIAL_STATEMENT_TITLE.search(" ".join(lines[index:index + 2]))
        )
        if not title_lines:
            continue

        candidates: dict[str, str] = {}
        for title_index in sorted(title_lines):
            start = max(0, title_index - 8)
            end = min(len(lines), title_index + 13)
            for line in lines[start:end]:
                candidate = _entity_candidate(line)
                if candidate:
                    candidates.setdefault(normalise_entity_name(candidate), candidate)

        # If the statement heading is accompanied by conflicting legal names,
        # leave it for source review instead of selecting one by line order.
        if len(candidates) == 1:
            return next(iter(candidates.values())), page_number
        if len(candidates) > 1:
            return None
    return None


def detect_document_entity_name(source_pages: object) -> str | None:
    """Return a conservative legal-name candidate from the cover or a statement page."""
    detected = _detect_document_entity(source_pages)
    return detected[0] if detected else None


def document_identity_review(
    *,
    document_id: int,
    filename: str,
    company_id: int,
    business_name: str,
    parsed: dict,
) -> dict:
    """Compare the entered business with a source name and validate any prior confirmation."""
    detected = _detect_document_entity(parsed.get("source_pages"))
    if not detected:
        return {
            "document_id": document_id,
            "filename": filename,
            "business_name": business_name,
            "detected_entity_name": None,
            "source_page": None,
            "status": "not_detected",
            "relationship": None,
        }
    source_name, source_page = detected

    if normalise_entity_name(source_name) == normalise_entity_name(business_name):
        status = "matched"
        relationship = None
    else:
        confirmation = parsed.get("document_identity_confirmation")
        confirmation_matches = (
            isinstance(confirmation, dict)
            and confirmation.get("company_id") == company_id
            and normalise_entity_name(confirmation.get("business_name"))
            == normalise_entity_name(business_name)
            and normalise_entity_name(confirmation.get("source_entity_name"))
            == normalise_entity_name(source_name)
            and confirmation.get("relationship") == "same_business_other_name"
        )
        if confirmation_matches:
            status = "confirmed"
            relationship = confirmation["relationship"]
        else:
            status = "needs_confirmation"
            relationship = None

    return {
        "document_id": document_id,
        "filename": filename,
        "business_name": business_name,
        "detected_entity_name": source_name,
        "source_page": source_page,
        "status": status,
        "relationship": relationship,
    }


async def review_document_identities(
    db,
    *,
    company_id: int,
    user_id: int,
    business_name: str,
    document_ids: list[int],
) -> list[dict]:
    """Load owner-scoped source metadata and compare every selected document."""
    if not document_ids:
        return []
    placeholders = ",".join("?" for _ in document_ids)
    async with db.execute(
        f"""SELECT id, company_id, filename, raw_provider_response
            FROM documents WHERE id IN ({placeholders}) AND company_id=? AND user_id=?""",
        (*document_ids, company_id, user_id),
    ) as cur:
        rows = await cur.fetchall()
    by_id = {int(row["id"]): row for row in rows}
    if len(by_id) != len(set(document_ids)):
        raise ValueError("One or more selected financial statements could not be checked against this business.")
    reviews = []
    for document_id in document_ids:
        row = by_id[document_id]
        try:
            parsed = json.loads(row["raw_provider_response"] or "{}")
        except (TypeError, ValueError):
            parsed = {}
        if not isinstance(parsed, dict):
            parsed = {}
        reviews.append(document_identity_review(
            document_id=document_id,
            filename=row["filename"],
            company_id=company_id,
            business_name=business_name,
            parsed=parsed,
        ))
    return reviews


def save_identity_confirmation(
    parsed: dict,
    *,
    company_id: int,
    business_name: str,
    source_entity_name: str,
    relationship: str,
) -> dict:
    """Return parsed extraction JSON with a confirmation bound to the current names."""
    updated = dict(parsed)
    updated["document_identity_confirmation"] = {
        "company_id": company_id,
        "business_name": business_name,
        "source_entity_name": source_entity_name,
        "relationship": relationship,
        "confirmed_at": datetime.now(timezone.utc).isoformat(),
    }
    return updated
