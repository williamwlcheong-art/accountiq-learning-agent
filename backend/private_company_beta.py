"""Resolve a private-owner beta from a versioned, auditable Damodaran source.

There is deliberately no numerical fallback and no AI-supplied beta. Activity
rules only select a published industry; they never alter its beta or cohort.
Relevering for the subject's capital structure belongs in the valuation model.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
from datetime import date
from functools import lru_cache
from pathlib import Path


DEFAULT_SOURCE = Path(__file__).parent / "reference_data" / "damodaran-2026-rest.json"
PEER_ACTIVITY_SOURCE = Path(__file__).parent / "reference_data" / "industry-activity-peer-evidence.json"
REGION = "Australia, NZ and Canada"
MAX_SOURCE_AGE_DAYS = 548

# These are narrow activity mappings, reviewed against the supplied industry's
# constituent SIC codes. Broad labels such as "services" or "automotive" do not
# qualify. New mappings require a specific activity and supporting constituents.
_ACTIVITY_RULES = (
    {"id": "collision_repair", "industry": "Business & Consumer Services", "sics": ["7500"],
     "pattern": re.compile(r"\b(?:panel\s*beat(?:ing|ers?)|collision\s+and\s+panel\s+repairs?|collision\s+repairs?|(?:auto|vehicle|car)\s+body\s+repairs?|smash\s+repairs?)\b", re.I),
     "report_activity_summary": "collision and panel repair operations",
     "rationale": "Collision/body repair activity matches regional industry members classified under SIC 7500, including AMA and Boyd; this is the broader industry beta, not a bespoke repair-only beta."},
    {"id": "auto_parts_manufacturing", "industry": "Auto Parts", "sics": ["3714"],
     "pattern": re.compile(r"\b(?:(?:manufactur(?:e|es|ing)|produc(?:e|es|ing))\s+(?:automotive|vehicle|car)\s+(?:parts|components)|(?:automotive|vehicle|car)\s+(?:parts|components)\s+manufactur(?:er|ers|ing))\b", re.I),
     "report_activity_summary": "automotive parts manufacturing",
     "rationale": "Explicit automotive parts manufacturing activity matches regional Auto Parts members classified under SIC 3714."},
    {"id": "fencing_installation", "industry": "Engineering/Construction", "sics": ["1540"],
     "pattern": re.compile(r"\b(?:fenc(?:e|ing)\s+(?:compan(?:y|ies)|contractors?|installers?|installations?)|(?:install(?:s|ed|ing|ation|ations)?|erect(?:s|ed|ing|ion|ions)?|construct(?:s|ed|ing|ion|ions)?)\s+(?:of\s+)?(?:(?:agricultural|commercial|electric|rural|security|chain[- ]link)\s+){0,3}fenc(?:e|es|ing))\b", re.I),
     "report_activity_summary": "fencing company operations and regional installations",
     "requires_installation_evidence": True,
     "rationale": "Fencing installation is a specialist construction/trade-contracting activity. Engineering/Construction is the closest published industry in the supplied Australia, NZ and Canada dataset. The matching indname list includes SHAPE Australia (ASX:SHA) and Bird Construction (TSX:BDT), both classified under SIC 1540 and both describing project-based construction contracting. The cohort is a broad proxy, not a fencing-specific peer group; the supplied regional member list contains no dedicated fencing company."},
)


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).strip().casefold().replace("&", "and"))


def _sentence_context(text: str, start: int, end: int | None = None) -> str:
    """Keep complete source sentences around an activity match for audit display."""
    end = start if end is None else end
    left = max((text.rfind(mark, 0, start) for mark in ".!?\n"), default=-1) + 1
    right_candidates = [position for mark in ".!?\n" if (position := text.find(mark, end)) >= 0]
    right = min(right_candidates) + 1 if right_candidates else len(text)
    return re.sub(r"\s+", " ", text[left:right]).strip()


def _numeric(value: object, label: str, *, optional: bool = False) -> float | None:
    if value is None and optional:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"Private-company beta source has invalid {label}; reimport the approved workbook.")
    return float(value)


@lru_cache(maxsize=4)
def _load_source(path: str, modified_ns: int, size: int) -> dict:
    del modified_ns, size  # Cache invalidates when the configured file changes.
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("expected a versioned source object")
        if data.get("schema_version") != 1 or not str(data.get("dataset_id", "")).startswith("damodaran-"):
            raise ValueError("unrecognised schema or dataset version")
        source_date = date.fromisoformat(data["as_of_date"])
        if data["dataset_id"] != f"damodaran-{source_date.year}-rest":
            raise ValueError("dataset version does not match the source date and region")
        if data["geography"] != REGION:
            raise ValueError(f"expected source geography {REGION}")
        for kind, sheet in [("beta", "Industry Averages"), ("constituents", "By industry")]:
            source = data["sources"][kind]
            if source["sheet"] != sheet or not source["filename"] or not re.fullmatch(r"[a-f0-9]{64}", source["sha256"]):
                raise ValueError(f"incomplete {kind} source provenance")
        if data["sources"]["beta"]["as_of_date"] != data["as_of_date"]:
            raise ValueError("conflicting source dates")
        names = set()
        if not data["industries"]:
            raise ValueError("no industries in source")
        for record in data["industries"]:
            name = _normalise(record["industry"])
            if not name or name in names:
                raise ValueError("missing or duplicate industry")
            names.add(name)
            count = _numeric(record["source_firm_count"], "firm count")
            if count < 0 or not count.is_integer():
                raise ValueError("invalid firm count")
            correlation = _numeric(record["market_correlation"], "market correlation", optional=True)
            if correlation is not None and not 0 <= correlation <= 1:
                raise ValueError("market correlation must be a fraction from 0 to 1, not a percentage number")
            for kind in ("unlevered", "levered"):
                market = _numeric(record[f"market_{kind}_beta"], f"market {kind} beta", optional=True)
                total = _numeric(record[f"total_{kind}_beta"], f"total {kind} beta", optional=True)
                if total is not None and (market is None or not correlation or
                        not math.isclose(total, market / correlation, rel_tol=1e-9, abs_tol=1e-10)):
                    raise ValueError(f"{record['industry']}: total {kind} beta does not reconcile to market beta / correlation")
            match = re.fullmatch(r"A(\d+):G\1", record["source_range"])
            columns = {"market_unlevered_beta": "C", "market_levered_beta": "D", "market_correlation": "E",
                       "total_unlevered_beta": "F", "total_levered_beta": "G"}
            if not match or any(record["source_cells"][field] != f"{column}{match[1]}" for field, column in columns.items()):
                raise ValueError("beta source columns do not match the workbook schema; total unlevered beta must be column F")
            members = record["constituents"]
            if record["constituent_count"] != len(members):
                raise ValueError("constituent count differs from imported membership")
            difference = None if record["is_aggregate"] else len(members) - count
            if record["constituent_count_difference"] != difference:
                raise ValueError("constituent count discrepancy has not been disclosed correctly")
            for member in members:
                if (member["geography"] != REGION or member["country"] not in {"Australia", "New Zealand", "Canada"}
                        or member["industry"] != record["industry"]):
                    raise ValueError("constituent region or industry does not match the selected dataset")
                if member["source_range"] != f"A{member['source_row']}:H{member['source_row']}":
                    raise ValueError("constituent source row is not traceable")
        return data
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Private-company beta source requires review: {exc}") from exc


def _evidence(description: str, sources: list[dict]) -> list[dict]:
    evidence = []
    if description.strip():
        evidence.append({"kind": "supplied business description", "url": "", "excerpt": description.strip()})
    for source in sources:
        if (source.get("status", "retrieved") == "retrieved"
                and source.get("source_type") in {"company website", "company website page"}
                and source.get("url") and source.get("excerpt")):
            evidence.append({"kind": source["source_type"], "url": source["url"],
                             "title": source.get("title", ""), "excerpt": str(source["excerpt"])})
    return evidence


def _activity_matches(evidence: list[dict]) -> list[dict]:
    matches = []
    for rule in _ACTIVITY_RULES:
        relevant = []
        for item in evidence:
            installation_evidence = None
            for match in rule["pattern"].finditer(item["excerpt"]):
                if rule.get("requires_installation_evidence"):
                    explicit_contractor = re.search(r"\b(?:fenc(?:e|ing)\s+(?:contractors?|installers?))\b", item["excerpt"], re.I)
                    installation_evidence = re.search(
                        r"\b(?:install(?:s|ed|ing|ation|ations)?|erect(?:s|ed|ing|ion|ions)?|construct(?:s|ed|ing|ion|ions)?)\b",
                        item["excerpt"], re.I,
                    )
                    if not explicit_contractor and not installation_evidence:
                        continue
                prefix = re.split(r"[.!?;\n]", item["excerpt"][:match.start()])[-1][-140:]
                # A mention can identify an excluded activity or the company's
                # customers. Neither establishes what the subject itself does.
                if re.search(r"\b(?:not|no|without)\b(?:\W+\w+){0,7}\W*$", prefix, re.I):
                    continue
                if re.search(r"\b(?:for|to|serve|serves|serving|support|supports|supporting|supply|supplies|supplying)\s+(?:(?:the|our|their|independent|local|professional|small)\s+){0,3}$", prefix, re.I):
                    continue
                suffix = item["excerpt"][match.end():match.end() + 70]
                if re.match(r"\s+(?:software|platforms?|systems?|equipment|training|consultants?|consultancy|insurance|marketing|supplies|suppliers?)\b", suffix, re.I):
                    continue
                excerpt_parts = [_sentence_context(item["excerpt"], match.start(), match.end())]
                if installation_evidence:
                    installation_sentence = _sentence_context(
                        item["excerpt"], installation_evidence.start(), installation_evidence.end()
                    )
                    if installation_sentence and installation_sentence not in excerpt_parts:
                        excerpt_parts.append(installation_sentence)
                relevant.append({
                    **item,
                    "excerpt": " ".join(part for part in excerpt_parts if part),
                    "matched_activity": match.group(0),
                    "activity_summary": rule["report_activity_summary"],
                })
                break
        if relevant:
            matches.append({**rule, "evidence": relevant})
    return matches


def _peer_activity(peers: list[dict], valuation_date: date) -> tuple[list[dict], dict]:
    """Join separately reviewed business descriptions to actual member tickers.

    Membership comes only from indname; annual reports corroborate the activity
    mapping and do not change cohort weights or beta values.
    """
    if not peers:
        return [], {}
    try:
        raw = PEER_ACTIVITY_SOURCE.read_bytes()
        research = json.loads(raw)
        if research["schema_version"] != 1:
            raise ValueError("unknown peer-activity schema")
        by_ticker = {peer["ticker"]: peer for peer in research["peers"]}
        output = []
        for member in peers:
            corroboration = by_ticker.get(member["ticker"])
            if corroboration:
                if corroboration["country"] != member["country"]:
                    raise ValueError("peer research country differs from regional constituent")
                sources = [source for source in corroboration["evidence_sources"]
                           if date.fromisoformat(source["published_date"]) <= valuation_date]
                summary_versions = [{
                    "effective_from": corroboration.get("activity_summary_effective_from"),
                    "summary": corroboration.get("activity_summary", ""),
                }, *corroboration.get("activity_summary_history", [])]
                eligible_summaries = [
                    version for version in summary_versions
                    if version.get("summary")
                    and (not version.get("effective_from")
                         or date.fromisoformat(version["effective_from"]) <= valuation_date)
                ]
                if sources and eligible_summaries:
                    summary = max(
                        eligible_summaries,
                        key=lambda version: version.get("effective_from") or "0001-01-01",
                    )["summary"]
                    member = {**member, "activity_summary": summary,
                              "evidence_sources": sources, "activity_limitations": corroboration["limitations"]}
            output.append(member)
        return output, {"filename": PEER_ACTIVITY_SOURCE.name, "sha256": hashlib.sha256(raw).hexdigest(),
                        "reviewed_on": research["reviewed_on"], "purpose": research["purpose"]}
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Private-company beta peer-activity evidence requires review: {exc}") from exc


def _configured_source() -> dict:
    path = Path(os.environ.get("ACCOUNTIQ_BETA_DATA_PATH") or DEFAULT_SOURCE).expanduser()
    try:
        stat = path.stat()
    except OSError as exc:
        raise ValueError("Private-company beta source is unavailable. Restore the approved Damodaran snapshot or configure ACCOUNTIQ_BETA_DATA_PATH.") from exc
    return _load_source(str(path.resolve()), stat.st_mtime_ns, stat.st_size)


def list_private_beta_industries() -> dict:
    """Published choices for an optional industry selection requiring review."""
    data = _configured_source()
    return {"as_of_date": data["as_of_date"], "geography": data["geography"],
            "industries": sorted(record["industry"] for record in data["industries"] if not record["is_aggregate"])}


def resolve_private_beta(*, industry_sector: str, business_description: str = "",
                         evidence_sources: list[dict] | None = None, industry_hint: str = "",
                         valuation_date: date | None = None, require_exact_industry: bool = False) -> dict:
    """Return source beta + full cohort provenance, or an actionable review error.

    ``industry_sector`` may explicitly select any published non-aggregate
    industry. A research/AI ``industry_hint`` cannot establish a classification
    by itself. Specific activity evidence can classify a generic sector; an
    incompatible explicit sector or mixed activities require human review.
    """
    data = _configured_source()
    as_of = date.fromisoformat(data["as_of_date"])
    effective_date = valuation_date or date.today()
    age = (effective_date - as_of).days
    if age < 0:
        raise ValueError(f"Private-company beta source is dated {as_of}, after valuation date {effective_date}; use a historical snapshot.")
    if age > MAX_SOURCE_AGE_DAYS:
        raise ValueError(f"Private-company beta source dated {as_of} is stale (over 18 months); import a current Damodaran source before issuing a valuation.")

    by_name = {_normalise(record["industry"]): record for record in data["industries"]}
    exact = by_name.get(_normalise(industry_sector))
    if require_exact_industry and exact is None:
        raise ValueError("Private-company beta needs a confirmed industry from the published list; the supplied selection is not recognised.")
    matches = _activity_matches(_evidence(business_description, evidence_sources or []))
    activities = {item["industry"] for item in matches}
    if len(activities) > 1 or (exact and activities and exact["industry"] not in activities):
        raise ValueError("Private-company beta industry evidence conflicts or covers multiple activities; confirm the principal activity and review the industry mapping.")
    if exact:
        selected = exact
        selection_method = "explicit published industry"
        rationale = f"Selected the supplied industry '{exact['industry']}' exactly from the regional Damodaran dataset."
    elif matches:
        selected = by_name.get(_normalise(matches[0]["industry"]))
        if selected is None:
            raise ValueError("The reviewed activity mapping is absent from the configured beta source; review the source version.")
        selection_method = "reviewed activity mapping"
        rationale = matches[0]["rationale"]
    else:
        hint_note = f" The research hint '{industry_hint}' needs supporting business evidence." if industry_hint else ""
        raise ValueError("Private-company beta needs a confirmed Damodaran industry or specific business-activity evidence; generic SME/services labels cannot default to beta 1.0." + hint_note)

    if selected.get("is_aggregate"):
        raise ValueError("A total-market beta cannot replace the client's operating-industry beta; select a supported industry.")
    beta = selected["total_unlevered_beta"]
    if beta is None or beta <= 0 or selected["source_firm_count"] <= 0:
        raise ValueError(f"Damodaran's '{selected['industry']}' total unlevered beta is missing/nonpositive or has no firms; a reviewed alternative source is required.")
    relevant_sics = {sic for item in matches if item["industry"] == selected["industry"] for sic in item["sics"]}
    peers = [member for member in selected["constituents"] if member["sic"] in relevant_sics]
    if matches and not peers:
        raise ValueError("Activity mapping lacks the supporting regional constituents in the configured source; review the mapping.")
    # An activity-mapped industry needs its SIC-matched members to support the
    # mapping. For an explicit reviewer choice, show every cohort member for
    # which reviewed public activity evidence exists, without implying those
    # activities validate the subject's choice or establish regression weights.
    if exact and not matches:
        peers = list(selected["constituents"])
    peers, peer_provenance = _peer_activity(peers, effective_date)
    if exact and not matches:
        peers = [peer for peer in peers if peer.get("evidence_sources")]
    limitations = [data["membership_limitation"],
                  "This is a broad industry risk estimate derived from listed constituents for a completely undiversified investor; it is not a transaction-multiple comparable set."]
    difference = selected["constituent_count_difference"]
    if difference:
        limitations.append(f"The beta workbook reports {selected['source_firm_count']} firms; the regional companion list contains {selected['constituent_count']}. Do not treat the membership list as a reconciled returns-estimation sample.")
    if selected["source_firm_count"] < 5:
        limitations.append("The selected industry has fewer than five firms; the small sample requires valuation review.")
    return copy.deepcopy({
        "total_unlevered_beta": beta,
        "industry": selected["industry"],
        "as_of_date": data["as_of_date"],
        "valuation_date": effective_date.isoformat(),
        "geography": data["geography"],
        "dataset_id": data["dataset_id"],
        "investor_basis": data["investor_basis"],
        "market_unlevered_beta": selected["market_unlevered_beta"],
        "market_correlation": selected["market_correlation"],
        "total_levered_beta": selected["total_levered_beta"],
        "total_levered_beta_usage": "Reference only; not the selected beta. Relever total unlevered beta for the subject capital structure if applicable.",
        "source_firm_count": selected["source_firm_count"],
        "constituent_count": selected["constituent_count"],
        "constituent_count_difference": difference,
        "constituents": selected["constituents"],
        "relevant_peers": peers,
        "selection_method": selection_method,
        "selection_rationale": rationale,
        "selection_evidence": [item for match in matches for item in match["evidence"]],
        "industry_hint": industry_hint,
        "source_provenance": {"beta": {**data["sources"]["beta"], "range": selected["source_range"],
                                      "cells": selected["source_cells"]},
                              "constituents": data["sources"]["constituents"]},
        "peer_activity_provenance": peer_provenance,
        "limitations": limitations,
    })
