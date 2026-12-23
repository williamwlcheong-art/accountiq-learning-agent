"""Tests for the no-provider public-source evidence collector."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest


BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import evidence_research
from evidence_research import EvidenceSource, collect_evidence_research_sync, evidence_sources_table


def test_global_site_theme_classes_do_not_hide_the_whole_business_page():
    _, text, _ = evidence_research._extract_page('''<html><body class="tweak-menu-style-light has-reviews">
      <nav>Navigation promotion</nav><main class="index-navigation">
      <p>We provide collision repairs and spray painting for commercial and private customers.</p>
      <section class="testimonials"><p>Best company ever.</p></section>
      </main></body></html>''')
    assert 'collision repairs' in text
    assert 'Navigation promotion' not in text
    assert 'Best company ever' not in text


def test_evidence_research_collects_only_approved_company_sources(monkeypatch):
    requested: list[tuple[str, str]] = []

    def fake_fetch(url: str, source_type: str):
        requested.append((url, source_type))
        if url.endswith("/about"):
            return (
                EvidenceSource(
                    url=url,
                    title="Example Towing - About",
                    source_type=source_type,
                    retrieved_at="2026-07-17T00:00:00+00:00",
                    excerpt="Example Towing provides roadside assistance, vehicle recovery and fleet support across Auckland.",
                ),
                [],
            )
        return (
            EvidenceSource(
                url=url,
                title="Example Towing",
                source_type=source_type,
                retrieved_at="2026-07-17T00:00:00+00:00",
                excerpt="Example Towing offers 24-hour towing, roadside assistance and commercial fleet support.",
            ),
            ["/about", "https://unrelated.example.com/about"],
        )

    monkeypatch.setattr(evidence_research, "_fetch_source", fake_fetch)
    monkeypatch.setattr(evidence_research, "_is_public_host", lambda _host: True)

    brief = collect_evidence_research_sync(
        company_name="Example Towing Limited",
        company_location="Auckland",
        industry_sector="Towing and recovery",
        company_website="https://example.co.nz",
        public_source_urls=["https://companies-register.example.org/example-towing"],
    )

    assert requested == [
        ("https://example.co.nz", "company website"),
        ("https://companies-register.example.org/example-towing", "management-supplied public source"),
        ("https://example.co.nz/about", "company website page"),
    ]
    assert len(brief.evidence_sources) == 3
    assert "24-hour towing" in brief.company_summary
    assert "open-web discovery" in brief.sector_summary
    assert brief.sources == [
        "https://example.co.nz",
        "https://companies-register.example.org/example-towing",
        "https://example.co.nz/about",
    ]


def test_evidence_research_rejects_private_network_sources():
    with pytest.raises(ValueError, match="public internet host"):
        collect_evidence_research_sync(
            company_name="Private Target",
            company_location="Auckland",
            industry_sector="Services",
            company_website="http://127.0.0.1/internal",
        )


@pytest.mark.parametrize("industry_sector", ["General SME", ""])
def test_evidence_research_does_not_present_missing_sector_as_an_industry(industry_sector):
    brief = collect_evidence_research_sync(
        company_name="Comvita Limited",
        company_location="New Zealand",
        industry_sector=industry_sector,
    )

    if industry_sector:
        assert "No specific operating sector has been confirmed for Comvita Limited" in brief.sector_summary
        assert "not an industry classification" in brief.sector_summary
    else:
        assert "No operating sector was supplied for Comvita Limited" in brief.sector_summary
    assert "treats Comvita Limited as operating in General SME" not in brief.sector_summary


def test_company_page_redirect_preserves_trailing_slash(monkeypatch):
    import httpx

    monkeypatch.setattr(evidence_research, "_is_public_host", lambda _host: True)
    visited = []
    def respond(request):
        visited.append(str(request.url))
        if request.url.path == "/about":
            return httpx.Response(301, headers={"location": "/about/"})
        return httpx.Response(200, headers={"content-type": "text/html"}, text=
            "<p>We manufacture frozen meals for hospitals and schools across Otago.</p>")
    actual_client = httpx.Client
    monkeypatch.setattr(evidence_research.httpx, "Client", lambda **kwargs: actual_client(
        transport=httpx.MockTransport(respond), **kwargs))
    record, _ = evidence_research._fetch_source("https://client.example/about", "company website page")
    assert visited == ["https://client.example/about", "https://client.example/about/"]
    assert record.status == "retrieved" and "frozen meals" in record.excerpt


@pytest.mark.parametrize("encoding", ["identity", "gzip", "deflate"])
def test_source_reads_a_bounded_prefix_and_closes_stream(monkeypatch, encoding):
    import gzip
    import zlib
    import httpx

    body = b"<p>Industrial pumps for commercial customers in New Zealand.</p>" * 1000
    encoded = {"identity": body, "gzip": gzip.compress(body), "deflate": zlib.compress(body)}[encoding]
    streams = []

    class TrackedStream(httpx.SyncByteStream):
        def __init__(self):
            self.read = 0
            self.closed = False

        def __iter__(self):
            for offset in range(0, len(encoded), 16):
                chunk = encoded[offset:offset + 16]
                self.read += len(chunk)
                yield chunk

        def close(self):
            self.closed = True

    def respond(request):
        stream = TrackedStream()
        streams.append(stream)
        return httpx.Response(200, headers={"content-type": "text/html", "content-encoding": encoding}, stream=stream)

    actual_client = httpx.Client
    monkeypatch.setattr(evidence_research, "MAX_RESPONSE_BYTES", 128)
    monkeypatch.setattr(evidence_research, "_is_public_host", lambda _host: True)
    monkeypatch.setattr(evidence_research.httpx, "Client", lambda **kwargs: actual_client(
        transport=httpx.MockTransport(respond), **kwargs))
    record, _ = evidence_research._fetch_source("https://client.example/about", "company website")
    assert "Industrial pumps" in record.excerpt
    assert len(record.excerpt) <= 128
    assert streams[0].read <= 128
    assert streams[0].closed


def test_source_rejects_unsupported_encoding(monkeypatch):
    import httpx

    monkeypatch.setattr(evidence_research, "_is_public_host", lambda _host: True)
    actual_client = httpx.Client
    transport = httpx.MockTransport(lambda request: httpx.Response(
        200, headers={"content-type": "text/html", "content-encoding": "unsupported"},
        stream=httpx.ByteStream(b"unread"),
    ))
    monkeypatch.setattr(evidence_research.httpx, "Client", lambda **kwargs: actual_client(transport=transport, **kwargs))
    with pytest.raises(ValueError, match="unsupported content encoding"):
        evidence_research._fetch_source("https://client.example/about", "company website")


def test_source_rejects_incomplete_compressed_content(monkeypatch):
    import gzip
    import httpx

    body = gzip.compress(b"<p>Example manufactures industrial pumps for commercial customers.</p>")[:-5]
    monkeypatch.setattr(evidence_research, "_is_public_host", lambda _host: True)
    actual_client = httpx.Client
    transport = httpx.MockTransport(lambda request: httpx.Response(
        200, headers={"content-type": "text/html", "content-encoding": "gzip"},
        stream=httpx.ByteStream(body),
    ))
    monkeypatch.setattr(evidence_research.httpx, "Client", lambda **kwargs: actual_client(transport=transport, **kwargs))
    with pytest.raises(ValueError, match="incomplete compressed response"):
        evidence_research._fetch_source("https://client.example/about", "company website")


def test_dns_outage_records_unretrieved_source_without_aborting_financial_report(monkeypatch):
    monkeypatch.setattr(evidence_research, "_is_public_host", lambda _host: False)
    brief = collect_evidence_research_sync(
        company_name="Unknown Business", company_location="New Zealand", industry_sector="Services",
        company_website="https://unavailable.example.com",
    )
    assert brief.evidence_sources[0].status == "not_retrieved"
    assert "No approved public source could be retrieved" in brief.company_summary


def test_no_public_source_is_distinguished_from_retrieval_failure():
    brief = collect_evidence_research_sync(
        company_name="Offline Business Limited",
        company_location="Hamilton",
        industry_sector="Manufacturing",
    )

    assert brief.sources == []
    assert brief.evidence_sources == []
    assert "No public source was supplied" in brief.company_summary
    assert "not independently researched" in brief.company_summary
    assert any("No public source was supplied" in item for item in brief.limitations)
    assert not any("could be retrieved" in item for item in brief.limitations)


def test_evidence_source_table_keeps_failed_source_out_of_factual_support():
    table = evidence_sources_table(
        [
            EvidenceSource(
                url="https://example.co.nz",
                title="Example",
                source_type="company website",
                retrieved_at="2026-07-17T00:00:00+00:00",
                excerpt="Example public business description.",
            ),
            EvidenceSource(
                url="https://unavailable.example.co.nz",
                title="Source not retrieved",
                source_type="management-supplied public source",
                retrieved_at="2026-07-17T00:00:00+00:00",
                excerpt="",
                status="not_retrieved",
                error="503 service unavailable",
            ),
        ]
    )

    assert "Reviewed public excerpt" in table["rows"][0][2]
    from main import _source_support_description_is_thin
    assert not _source_support_description_is_thin(table["rows"][0][2])
    assert "not retrieved" in table["rows"][1][2]
    assert "not used for a factual claim" in table["rows"][1][2]
    assert not _source_support_description_is_thin(table["rows"][1][2])


@pytest.mark.asyncio
async def test_slow_research_cannot_hold_report_generation_indefinitely(monkeypatch):
    def stalled_research(*, stop_requested, **kwargs):
        # Simulate a resolver or TLS setup stalled outside the HTTP timeout.
        stop_requested.wait(timeout=2)
        return None

    monkeypatch.setattr(evidence_research, 'collect_evidence_research_sync', stalled_research)
    monkeypatch.setattr(evidence_research, 'RESEARCH_TIMEOUT_SECONDS', 0.02)
    brief = await evidence_research.collect_evidence_research(
        company_name='Timeout example', company_location='', industry_sector='',
        company_website='https://example.com',
    )
    assert brief.sources == ['https://example.com']
    assert brief.evidence_sources[0].status == 'not_retrieved'
    assert 'time limit' in brief.evidence_sources[0].error
    assert 'no website facts' in ' '.join(brief.limitations)


@pytest.mark.asyncio
async def test_timeout_preserves_completed_company_evidence(monkeypatch):
    import threading

    release = threading.Event()

    def fetch(url, source_type):
        if source_type == "company website":
            return EvidenceSource(
                url=url, title="Example Manufacturing", source_type=source_type,
                retrieved_at="2026-12-18T00:00:00+00:00",
                excerpt="Example Manufacturing manufactures industrial pumps for commercial customers in New Zealand.",
            ), ["/about"]
        release.wait(timeout=0.3)
        raise TimeoutError("Child page stalled")

    monkeypatch.setattr(evidence_research, "_fetch_source", fetch)
    monkeypatch.setattr(evidence_research, "RESEARCH_TIMEOUT_SECONDS", 0.05)
    try:
        brief = await evidence_research.collect_evidence_research(
            company_name="Example Manufacturing", company_location="NZ", industry_sector="Manufacturing",
            company_website="https://example.com",
        )
    finally:
        release.set()
    assert brief.evidence_sources[0].status == "retrieved"
    assert brief.client_background
    assert "industrial pumps" in brief.company_summary
    assert any("time limit" in limitation for limitation in brief.limitations)


@pytest.mark.asyncio
async def test_timeout_marks_only_unfinished_requested_sources(monkeypatch):
    import threading

    release = threading.Event()

    def fetch(url, source_type):
        if source_type == "company website":
            return EvidenceSource(
                url=url, title="Example Pumps", source_type=source_type,
                retrieved_at="2026-12-18T00:00:00+00:00",
                excerpt="Example Pumps manufactures industrial pumps for commercial customers in New Zealand.",
            ), []
        release.wait(timeout=0.3)
        raise TimeoutError("Public document stalled")

    monkeypatch.setattr(evidence_research, "_fetch_source", fetch)
    monkeypatch.setattr(evidence_research, "RESEARCH_TIMEOUT_SECONDS", 0.05)
    try:
        brief = await evidence_research.collect_evidence_research(
            company_name="Example Pumps", company_location="NZ", industry_sector="Manufacturing",
            company_website="https://example.com", public_source_urls=["https://example.org/accounts"],
        )
    finally:
        release.set()
    assert [source.status for source in brief.evidence_sources[:2]] == ["retrieved", "not_retrieved"]
    assert "time limit" in brief.evidence_sources[1].error
    assert brief.client_background
