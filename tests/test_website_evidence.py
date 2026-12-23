from datetime import datetime, timezone
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from website_evidence import reuse_recent_company_website_evidence


NOW = datetime(2026, 10, 10, 6, 0, tzinfo=timezone.utc)


def _prior(url="https://example.co.nz"):
    return {
        "evidence_sources": [{
            "url": url,
            "title": "Company website",
            "source_type": "company website",
            "retrieved_at": "2026-10-09T06:00:00+00:00",
            "excerpt": "We install rural and commercial fencing across New Zealand.",
            "status": "retrieved",
        }],
        "client_background": [{
            "topic": "Products and services",
            "text": "The company installs rural and commercial fencing.",
            "source_url": url,
            "source_text": "We install rural and commercial fencing across New Zealand.",
            "retrieved_at": "2026-10-09T06:00:00+00:00",
        }],
    }


def test_recent_same_site_evidence_is_reused_with_original_timestamp_and_notice():
    current = {
        "company_summary": "No approved public source could be retrieved.",
        "sources": [],
        "evidence_sources": [{
            "url": "https://www.example.co.nz", "source_type": "company website",
            "status": "error", "excerpt": "", "retrieved_at": "2026-10-10T06:00:00+00:00",
        }],
        "client_background": [],
        "limitations": ["None of the supplied public URLs could be retrieved, so no website facts are used in the report."],
    }

    result = reuse_recent_company_website_evidence(
        current, "https://www.example.co.nz", [_prior()], now=NOW,
    )

    assert result["client_background"][0]["text"] == "The company installs rural and commercial fencing."
    assert result["evidence_sources"][-1]["retrieved_at"] == "2026-10-09T06:00:00+00:00"
    assert result["evidence_sources"][-1]["cache_reused"] is True
    assert result["client_background_reuse"]["used"] is True
    assert "last retrieved on 2026-10-09" in result["limitations"][-1]
    assert not any("no website facts are used" in item.lower() for item in result["limitations"])


def test_fresh_website_facts_are_never_replaced_by_cached_facts():
    current = {
        "evidence_sources": [{
            "url": "https://example.co.nz", "source_type": "company website",
            "status": "retrieved", "excerpt": "Current source text.",
        }],
        "client_background": [{
            "topic": "Products", "text": "Current fact", "source_url": "https://example.co.nz",
        }],
    }

    result = reuse_recent_company_website_evidence(current, "https://example.co.nz", [_prior()], now=NOW)

    assert result["client_background"] == current["client_background"]
    assert "client_background_reuse" not in result


def test_evidence_from_another_site_or_older_than_30_days_is_not_reused():
    current = {"evidence_sources": [], "client_background": [], "limitations": []}
    stale = _prior()
    stale["evidence_sources"][0]["retrieved_at"] = "2026-08-01T06:00:00+00:00"
    stale["client_background"][0]["retrieved_at"] = "2026-08-01T06:00:00+00:00"

    wrong_site = reuse_recent_company_website_evidence(
        current, "https://other.example.co.nz", [_prior()], now=NOW,
    )
    old = reuse_recent_company_website_evidence(
        current, "https://example.co.nz", [stale], now=NOW,
    )

    assert not wrong_site.get("client_background")
    assert not old.get("client_background")
