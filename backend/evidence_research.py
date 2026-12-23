"""No-provider public-source research for AccountIQ reports.

This module deliberately does not use a generative-AI service or a search API.
It only retrieves URLs that a user has supplied, follows a small number of
same-domain company pages, and returns an auditable evidence brief.  That keeps
the no-key reporting path useful without representing unverified web content as
independent due diligence.
"""

from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
import threading
import zlib
from queue import Empty, SimpleQueue
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Iterable
from urllib.parse import urljoin, urlparse

import httpx
from pydantic import BaseModel, Field

from client_background import build_client_background


MAX_SOURCE_URLS = 10
MAX_RETRIEVED_SOURCES = 8
MAX_COMPANY_PAGES = 3
MAX_RESPONSE_BYTES = 1_000_000
REQUEST_TIMEOUT_SECONDS = 12
RESEARCH_TIMEOUT_SECONDS = 35
MAX_REDIRECTS = 3
_INTERESTING_COMPANY_PATH = re.compile(
    r"(?:about|company|our-story|who-we-are|services|what-we-do|solutions|products|fleet|locations)",
    re.IGNORECASE,
)


class EvidenceSource(BaseModel):
    """A single public source actually reviewed by the evidence collector."""

    url: str
    title: str
    source_type: str
    retrieved_at: str
    excerpt: str
    status: str = "retrieved"
    error: str = ""
    background_topics: list[str] = Field(default_factory=list)


class EvidenceResearchBrief(BaseModel):
    """Deterministic research context consumed by valuation and credit reports."""

    company_summary: str
    sector_summary: str
    comparable_transactions: str
    ev_ebitda_low: float = 3.5
    ev_ebitda_high: float = 5.0
    risk_free_rate: float = 4.0
    erp: float = 5.5
    # Selected from the versioned private-company beta registry before valuation.
    # A research outage or unknown industry must never become beta = 1.
    industry_beta: float | None = None
    industry_category: str
    inflation_rate: float = 2.5
    sources: list[str] = Field(default_factory=list)
    evidence_sources: list[EvidenceSource] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    research_mode: str = "evidence"
    client_background: list[dict[str, str]] = Field(default_factory=list)


class _PageParser(HTMLParser):
    """Small dependency-free extractor for readable website text and links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.description = ""
        self.text_parts: list[str] = []
        self.links: list[str] = []
        self._ignore_depth = 0
        self._in_title = False
        self._stack: list[tuple[str, bool]] = []
        self._block: list[str] = []

    def _flush(self) -> None:
        text = re.sub(r"\s+", " ", " ".join(self._block)).strip()
        if text and text not in self.text_parts:
            self.text_parts.append(text)
        self._block = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {name.lower(): value or "" for name, value in attrs}
        lowered = tag.lower()
        # Navigation links are useful for discovery even when their text is not.
        if lowered == "a" and attributes.get("href"):
            self.links.append(attributes["href"])
        if lowered == "title":
            self._in_title = True
        elif lowered == "meta":
            name = attributes.get("name", "").lower()
            property_name = attributes.get("property", "").lower()
            if name == "description" or property_name == "og:description":
                self.description = self.description or attributes.get("content", "")
        if lowered in {"p", "div", "section", "article", "li", "br", "h1", "h2", "h3", "h4"}:
            self._flush()
        if lowered in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
            return
        identity = attributes.get("class", "") + " " + attributes.get("id", "")
        ignored = lowered in {"script", "style", "noscript", "svg", "template", "nav", "footer", "form", "aside"} or (lowered not in {"html", "body", "main", "article"} and bool(
            re.search(r"(?:^|[\s_-])(?:menu|cookies?|testimonials?|reviews|navigation)(?:$|[\s_-])", identity, re.I)
        )) or attributes.get("aria-hidden") == "true"
        self._stack.append((lowered, ignored))
        if ignored:
            self._ignore_depth += 1

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.lower()
        if lowered == "title":
            self._in_title = False
        if lowered in {"p", "div", "section", "article", "li", "h1", "h2", "h3", "h4"}:
            self._flush()
        for index in range(len(self._stack) - 1, -1, -1):
            if self._stack[index][0] == lowered:
                self._ignore_depth -= sum(ignored for _, ignored in self._stack[index:])
                del self._stack[index:]
                break

    def close(self) -> None:
        super().close()
        self._flush()

    def handle_data(self, data: str) -> None:
        cleaned = re.sub(r"\s+", " ", data).strip()
        if not cleaned or self._ignore_depth:
            return
        if self._in_title:
            self.title_parts.append(cleaned)
        else:
            self._block.append(cleaned)


def _is_public_host(hostname: str) -> bool:
    """Return whether a hostname resolves only to public network addresses."""
    host = (hostname or "").strip().lower().strip("[]").rstrip(".")
    if not host or host == "localhost" or host.endswith((".localhost", ".local")):
        return False
    try:
        literal = ipaddress.ip_address(host)
        return literal.is_global
    except ValueError:
        pass
    try:
        addresses = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror:
        return False
    resolved: set[str] = {record[4][0] for record in addresses if record[4]}
    if not resolved:
        return False
    try:
        return all(ipaddress.ip_address(address).is_global for address in resolved)
    except ValueError:
        return False


def _validate_research_url(url: str, *, resolve: bool = True) -> str:
    """Validate a public web URL before a server-side fetch."""
    raw = str(url or "").strip()
    parsed = urlparse(raw)
    if (
        not raw
        or len(raw) > 2048
        or parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or any(char.isspace() for char in raw)
        or parsed.port not in {None, 80, 443}
    ):
        raise ValueError("Source must be a full public HTTP(S) URL using port 80 or 443")
    host = parsed.hostname.lower().rstrip(".")
    private_host = host == "localhost" or "." not in host or host.endswith((".localhost", ".local", ".internal"))
    try:
        private_host = not ipaddress.ip_address(host).is_global
    except ValueError:
        pass
    if private_host or (resolve and not _is_public_host(host)):
        raise ValueError("Source URL must resolve to a public internet host")
    # Preserve the server's path: stripping a slash on a redirect can cause an
    # endless /about -> /about/ -> /about redirect loop on ordinary websites.
    return raw


def _canonical_url(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(fragment="").geturl().rstrip("/")


def _same_host(left: str, right: str) -> bool:
    return (urlparse(left).hostname or "").lower().rstrip(".") == (
        urlparse(right).hostname or ""
    ).lower().rstrip(".")


def _extract_page(html: str) -> tuple[str, str, list[str]]:
    parser = _PageParser()
    parser.feed(html)
    parser.close()
    title = re.sub(r"\s+", " ", " ".join(parser.title_parts)).strip()
    text = "\n".join(parser.text_parts).strip()
    description = re.sub(r"\s+", " ", parser.description).strip()
    # Prefer the actual business paragraphs over SEO descriptions and slogans.
    excerpt = text if len(text) >= 80 else description or text
    return title[:180] or "Public web page", excerpt[:14000], parser.links


def _read_source_prefix(response: httpx.Response) -> bytes:
    """Bound both transferred and decompressed bytes used for source evidence."""
    if response.is_stream_consumed:
        return response.content[:MAX_RESPONSE_BYTES]
    encoding = response.headers.get("content-encoding", "identity").strip().lower()
    if encoding not in {"identity", "gzip", "deflate"}:
        raise ValueError("Source uses an unsupported content encoding")
    decoder = None
    if encoding != "identity":
        decoder = zlib.decompressobj(16 + zlib.MAX_WBITS if encoding == "gzip" else zlib.MAX_WBITS)
    result = bytearray()
    transferred = 0
    for chunk in response.iter_raw(chunk_size=min(16_384, MAX_RESPONSE_BYTES)):
        chunk = chunk[:MAX_RESPONSE_BYTES - transferred]
        transferred += len(chunk)
        try:
            result.extend(decoder.decompress(chunk, MAX_RESPONSE_BYTES - len(result)) if decoder else chunk)
        except zlib.error as exc:
            raise ValueError("Source has an invalid compressed response") from exc
        if transferred >= MAX_RESPONSE_BYTES or len(result) >= MAX_RESPONSE_BYTES:
            break
    if decoder and not decoder.eof and transferred < MAX_RESPONSE_BYTES and len(result) < MAX_RESPONSE_BYTES:
        raise ValueError("Source has an incomplete compressed response")
    return bytes(result)


def _fetch_source(url: str, source_type: str) -> tuple[EvidenceSource, list[str]]:
    """Fetch one source with SSRF protections and a small redirect budget."""
    current = _validate_research_url(url)
    with httpx.Client(
        timeout=httpx.Timeout(REQUEST_TIMEOUT_SECONDS),
        follow_redirects=False,
        headers={"User-Agent": "Mozilla/5.0 (compatible; AccountIQ/1.0)",
                 "Accept": "text/html,application/xhtml+xml,text/plain", "Accept-Encoding": "identity"},
    ) as client:
        for _ in range(MAX_REDIRECTS + 1):
            _validate_research_url(current)
            with client.stream("GET", current) as response:
                if response.is_redirect:
                    location = response.headers.get("location", "")
                    if not location:
                        raise ValueError("Source returned a redirect without a destination")
                    current = _validate_research_url(urljoin(current, location))
                    continue
                response.raise_for_status()
                content_type = response.headers.get("content-type", "").lower()
                if "html" not in content_type and "text/plain" not in content_type:
                    raise ValueError("Source is not an HTML or text page")
                # Read only the prefix used for evidence. Calling get() first
                # would buffer the entire response before applying this limit.
                raw = _read_source_prefix(response)
                encoding = response.encoding or "utf-8"
                html = raw.decode(encoding, errors="replace")
                title, excerpt, links = _extract_page(html)
                if len(excerpt) < 40:
                    raise ValueError("Source did not contain enough readable public text")
                return (
                    EvidenceSource(
                        url=_canonical_url(str(response.url)),
                        title=title,
                        source_type=source_type,
                        retrieved_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                        excerpt=excerpt,
                    ),
                    links,
                )
    raise ValueError("Source redirected too many times")


def _source_failure(url: str, source_type: str, exc: Exception) -> EvidenceSource:
    return EvidenceSource(
        url=url,
        title="Source not retrieved",
        source_type=source_type,
        retrieved_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        excerpt="",
        status="not_retrieved",
        error=str(exc)[:220],
    )


def _normalise_urls(company_website: str, public_source_urls: Iterable[object] | object) -> list[tuple[str, str]]:
    candidates: list[tuple[str, str]] = []
    if company_website:
        candidates.append((str(company_website), "company website"))
    if isinstance(public_source_urls, str):
        links = re.split(r"[\n,]+", public_source_urls)
    elif isinstance(public_source_urls, Iterable):
        links = [str(item) for item in public_source_urls]
    elif public_source_urls:
        links = [str(public_source_urls)]
    else:
        links = []
    candidates.extend((url, "management-supplied public source") for url in links if url and url.strip())

    normalised: list[tuple[str, str]] = []
    seen: set[str] = set()
    for raw_url, source_type in candidates:
        # DNS and retrieval failures belong to the source ledger. They must not
        # abort accounts-based reporting before the per-source error handler.
        # Fetch still validates every resolved address and redirect destination.
        url = _canonical_url(_validate_research_url(raw_url, resolve=False))
        key = url.lower()
        if key in seen:
            continue
        seen.add(key)
        normalised.append((url, source_type))
    if len(normalised) > MAX_SOURCE_URLS:
        raise ValueError(f"Up to {MAX_SOURCE_URLS} public source URLs can be reviewed")
    return normalised


def _company_child_urls(homepage: str, links: Iterable[str]) -> list[str]:
    children: list[str] = []
    seen: set[str] = {_canonical_url(homepage).lower()}
    for href in links:
        candidate = urljoin(homepage, href)
        parsed = urlparse(candidate)
        if parsed.scheme not in {"http", "https"} or not _same_host(homepage, candidate):
            continue
        candidate = _canonical_url(candidate)
        if candidate.lower() in seen or not _INTERESTING_COMPANY_PATH.search(parsed.path):
            continue
        seen.add(candidate.lower())
        children.append(candidate)
    def priority(url: str) -> tuple[int, int]:
        path = urlparse(url).path
        about = bool(re.search(r"about|company|our-story|who-we-are", path, re.I))
        return (0 if about else 1, len(path))
    return sorted(children, key=priority)[:MAX_COMPANY_PAGES - 1]


def collect_evidence_research_sync(
    *,
    company_name: str,
    company_location: str,
    industry_sector: str,
    company_website: str = "",
    public_source_urls: Iterable[object] | object = (),
    stop_requested: threading.Event | None = None,
    progress: SimpleQueue | None = None,
) -> EvidenceResearchBrief:
    """Collect approved public-source evidence without a search or AI provider."""
    requested = _normalise_urls(company_website, public_source_urls)
    records: list[EvidenceSource] = []
    child_queue: list[str] = []

    def record_source(request_url: str, record: EvidenceSource) -> None:
        records.append(record)
        if progress is not None:
            progress.put((request_url, record))

    for url, source_type in requested:
        if stop_requested is not None and stop_requested.is_set():
            break
        if len(records) >= MAX_RETRIEVED_SOURCES:
            break
        try:
            record, links = _fetch_source(url, source_type)
            record_source(url, record)
            if source_type == "company website":
                child_queue.extend(_company_child_urls(record.url, links))
        except Exception as exc:
            record_source(url, _source_failure(url, source_type, exc))

    seen = {record.url.lower() for record in records}
    for child_url in child_queue:
        if stop_requested is not None and stop_requested.is_set():
            break
        if len(records) >= MAX_RETRIEVED_SOURCES or child_url.lower() in seen:
            continue
        seen.add(child_url.lower())
        try:
            record, _links = _fetch_source(child_url, "company website page")
            record_source(child_url, record)
        except Exception as exc:
            record_source(child_url, _source_failure(child_url, "company website page", exc))

    return _brief_from_records(company_name, company_location, industry_sector, records)


def _brief_from_records(company_name, company_location, industry_sector, records) -> EvidenceResearchBrief:
    retrieved = [record for record in records if record.status == "retrieved"]
    source_urls = [record.url for record in records]
    background = build_client_background(company_name, [record.model_dump() for record in records])
    for record in records:
        record.background_topics = list(dict.fromkeys(fact["topic"] for fact in background if fact["source_url"] == record.url))
    if background:
        company_summary = "\n\n".join(f"{fact['text']} Source: {fact['source_url']}" for fact in background)
    elif retrieved:
        company_summary = (
            f"Public pages were retrieved for {company_name}, but did not provide a clear company description suitable for this report. "
            "The client background requires management confirmation; no business facts have been inferred from navigation, marketing slogans or unrelated public sources."
        )
    elif records:
        company_summary = (
            f"No approved public source could be retrieved for {company_name}. "
            "The business description in this report is therefore limited to uploaded financial statements and management-supplied intake information."
        )
    else:
        company_summary = (
            f"No public source was supplied for {company_name}, so company background was not independently researched. "
            "The business description in this report is therefore limited to uploaded financial statements and management-supplied intake information."
        )

    sector = str(industry_sector or "").strip()
    location = company_location or "New Zealand"
    if not sector:
        sector_intro = f"No operating sector was supplied for {company_name} in {location}."
    elif sector.casefold() in {"general sme", "sme", "general small business"}:
        sector_intro = (
            f"No specific operating sector has been confirmed for {company_name}. "
            f"The profile uses {sector} as a broad category label in {location}, not an industry classification."
        )
    else:
        sector_intro = f"The report treats {company_name} as operating in {sector} in {location}."
    sector_summary = (
        f"{sector_intro} "
        "Evidence mode does not perform open-web discovery, paid database searches or automated comparable-transaction searches. "
        "Any sector growth rate, peer comparison, transaction multiple or regulatory conclusion requires a separately cited source."
    )
    limitations = [
        "Website content is public-source context, not independent verification of management claims.",
        "Discount-rate and multiple inputs use documented model conventions when independent market evidence is unavailable.",
    ]
    if not records:
        limitations.insert(0, "No public source was supplied; no company background facts were independently researched or used in the report.")
        limitations.insert(1, "Company background is limited to uploaded financial statements and management-supplied intake information.")
    else:
        limitations.insert(0, "Only the company website and public URLs supplied in the intake were reviewed; no open-web search was performed.")
    if records and not retrieved:
        limitations.insert(0, "None of the supplied public URLs could be retrieved, so no website facts are used in the report.")

    return EvidenceResearchBrief(
        company_summary=company_summary,
        sector_summary=sector_summary,
        comparable_transactions=(
            "No independent comparable-transaction evidence was retrieved in evidence mode. "
            "The EV/EBITDA cross-check is a documented model convention and is not a market-data conclusion."
        ),
        industry_category=sector,
        sources=source_urls,
        evidence_sources=records,
        limitations=limitations,
        client_background=background,
    )


async def collect_evidence_research(**kwargs) -> EvidenceResearchBrief:
    """Bound the whole research step, including DNS and TLS initialisation."""
    stopped = threading.Event()
    progress: SimpleQueue = SimpleQueue()
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(collect_evidence_research_sync, stop_requested=stopped, progress=progress, **kwargs),
            timeout=RESEARCH_TIMEOUT_SECONDS,
        )
    except TimeoutError:
        stopped.set()
        requested = _normalise_urls(kwargs.get("company_website", ""), kwargs.get("public_source_urls", ()))
        completed: dict[str, EvidenceSource] = {}
        while True:
            try:
                url, record = progress.get_nowait()
                completed[url] = record
            except Empty:
                break
        timeout_error = TimeoutError("Public-source research time limit reached; no facts from this source are used.")
        records = [completed.pop(url, None) or _source_failure(url, kind, timeout_error)
                   for url, kind in requested]
        records.extend(completed.values())
        brief = _brief_from_records(kwargs["company_name"], kwargs.get("company_location", ""), kwargs.get("industry_sector", ""), records)
        if completed or any(record.status == "retrieved" for record in records):
            brief.limitations.insert(0, "Public-source research reached its time limit. Completed sources were retained; remaining pages were not reviewed.")
        return brief


def evidence_sources_table(records: Iterable[dict] | Iterable[EvidenceSource]) -> dict:
    """Render the retained source ledger in a report-ready table."""
    rows: list[list[str]] = []
    for raw in records:
        record = raw if isinstance(raw, EvidenceSource) else EvidenceSource.model_validate(raw)
        if record.status == "retrieved":
            support = (
                f"Retrieved {record.retrieved_at}. Client background: {', '.join(record.background_topics)}. "
                "Published company claims; supporting passages retained with the report evidence."
                if record.background_topics else
                f"Retrieved {record.retrieved_at}. Reviewed for public background context; no client-specific claims "
                f"or current market assumptions are established by this page alone. Reviewed public excerpt: {record.excerpt[:280]}"
            )
        elif record.status == "curated":
            support = (
                f"Reviewed for the AccountIQ sector library at {record.retrieved_at}. "
                f"{record.excerpt[:280]}"
            )
        else:
            support = (
                f"Public source was supplied but not retrieved "
                f"({record.error or 'no readable public text'}); it was not used for a factual claim."
            )
        rows.append([record.title, record.url, support])
    return {
        "headers": ["Source", "URL", "Supports / used for"],
        "rows": rows,
    }
