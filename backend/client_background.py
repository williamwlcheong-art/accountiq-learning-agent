"""Source-bound company background for reports without a narrative provider.

Facts are selected from company pages, adapted to third-person report prose and
stored with the supporting sentence. This is deliberately conservative: website
claims do not establish contracts, asset ownership or financial performance.
"""
from __future__ import annotations

import re


_PROMOTION = re.compile(
    r"\b(?:best|leading|unrivalled|unmatched|unparalleled|premier|world.class|"
    r"why choose|call us|contact us|look no further|get a quote|testimonials?|"
    r"cookies?|privacy policy|copyright|guaranteed|guarantees?|proud|pride|"
    r"award.winning|reputation|satisfaction|most trust(?:ed|worthy)|most respected|most reliable)\b", re.I,
)
_VERBS = {
    "provide": "provides", "offer": "offers", "specialise": "specialises",
    "specialize": "specialises", "manufacture": "manufactures",
    "produce": "produces", "supply": "supplies", "distribute": "distributes",
    "design": "designs", "develop": "develops", "install": "installs",
    "deliver": "delivers", "sell": "sells", "operate": "operates",
    "serve": "serves", "cover": "covers", "support": "supports",
    "have": "has", "are": "is", "service": "services",
}


def _sentences(text: str) -> list[str]:
    return [part.strip(" •\t\r") for part in re.split(r"\n+|(?<=[.!?])\s+(?=[A-Z])", text) if part.strip()]


def _adapt(sentence: str, company_name: str) -> str:
    """Convert a retained factual clause to neutral, attributed report voice."""
    text = sentence.strip().rstrip(".! ")
    text = re.sub(r"\b[Ww]e['’]re\b", "We are", text)
    text = re.sub(r"\b[Ww]e['’]ve\b", "We have", text)
    for verb, singular in _VERBS.items():
        text = re.sub(rf"\b[Ww]e {verb}\b", f"the business {singular}", text)
    text = re.sub(r"\b[Oo]ur\b", "its", text)
    text = re.sub(r"\b[Uu]s\b", "the business", text)
    text = re.sub(r"\b(?:extensive|exceptional|outstanding|high.quality|state.of.the.art)\s+", "", text, flags=re.I)
    text = re.sub(r"\b(?:modern|highly skilled|passionate|well.established|perfect)\s+", "", text, flags=re.I)
    text = re.sub(r"\bwhich are for\b", "for", text)
    text = re.sub(r"\bwho have\b", "with", text)
    text = re.sub(r"\bBusiness\b", "business", text)
    text = re.sub(r"\b(?:LTD|Ltd)\b", "Limited", text)
    short_name = re.sub(r"\s+(?:limited|ltd)\.?$", "", company_name, flags=re.I)
    text = re.sub(rf"\b{re.escape(short_name)} have\b", f"{company_name} has", text, flags=re.I)
    # Do not turn residual first-person or reader-directed copy into report facts.
    if re.search(r"\b(?:we|you|your|I|my)\b", text, re.I):
        return ""
    text = text[:1].upper() + text[1:]
    return f"{text}."


def _service_lists(text: str) -> list[tuple[str, str]]:
    """Read explicit service lists even when the page uses headings, not prose."""
    lines = [line.strip(" •\t\r") for line in text.splitlines() if line.strip()]
    results = []
    for index, heading in enumerate(lines):
        if not re.fullmatch(r"(?:[\w&-]+\s+){0,7}(?:services|products)", heading, re.I):
            continue
        items = []
        for line in lines[index + 1:index + 9]:
            if (not 1 <= len(line.split()) <= 8 or _PROMOTION.search(line)
                    or re.search(r"[.!?:]|\b(?:find out|read more|learn more|home|about|contact|mission|we|our|your|if|could|might|would)\b", line, re.I)
                    or not re.search(r"[a-z]", line)):
                break
            items.append(line)
        if len(items) >= 2:
            label = "products" if heading.lower().endswith("products") else "services"
            results.append((f"Advertised {label} include " + "; ".join(items) + ".", "\n".join([heading, *items])))
    return results


def build_client_background(company_name: str, records: list[dict]) -> list[dict[str, str]]:
    """Select distinct business facts, without client names or industry templates."""
    candidates: list[tuple[int, dict[str, str]]] = []
    business_name = re.sub(r"\s+(?:limited|ltd)\.?$", "", company_name, flags=re.I)
    subject = rf"(?:we|{re.escape(business_name)}(?:\s+(?:limited|ltd))?|the (?:company|business)|our (?:business|company|services|team|fleet|workshop|installations|operations))"
    business_clause = re.compile(rf"\b{subject}\b", re.I)
    for record in records:
        if record.get("status", "retrieved") != "retrieved" or record.get("source_type") not in {"company website", "company website page"}:
            continue
        for text, original in _service_lists(record.get("excerpt", "")):
            candidates.append((0, {"topic": "Products, services and customers", "text": text,
                "source_url": record["url"], "source_title": record.get("title", "Company website"),
                "source_text": original, "retrieved_at": record.get("retrieved_at", "")}))
        for original in _sentences(record.get("excerpt", "")):
            sentence = re.sub(r"\b[Ww]e['’]re\b", "We are", original)
            sentence = re.sub(r"\b[Ww]e['’]ve\b", "We have", sentence)
            # Keep a self-contained factual clause before a conditional offer or
            # a separate promotional claim, without removing its qualifications.
            sentence = re.split(r",\s+(?:and if|so (?:get|contact)|however\b)|\s+however,", sentence, maxsplit=1, flags=re.I)[0]
            sentence = re.sub(r"^Although\s+", "", sentence, flags=re.I)
            offer = re.search(r",\s*(we (?:offer|provide|supply|manufacture)\b.+)", sentence, re.I)
            if offer:
                if re.search(r"\b(?:if|would|could|might|unless)\b", sentence[:offer.start()], re.I):
                    continue
                sentence = offer[1]
            resources = re.match(r"With (.+?)\s+we\s+(?:cover|provide|offer)\b", sentence, re.I)
            if resources:
                sentence = "We have " + resources[1]
            if not 9 <= len(sentence.split()) <= 65 or _PROMOTION.search(sentence):
                continue
            if not business_clause.search(sentence):
                continue
            # Preserve statements of uncertainty by excluding non-factual copy.
            if re.search(r"\b(?:if|would|could|might|aim|aims|aspire|not|never|no longer)\b", sentence, re.I):
                continue
            topic = ""
            if re.search(r"\b(?:fleet|workshop|facilit(?:y|ies)|plant|equipment|team of|employees|staff)\b", sentence, re.I) and re.search(r"\b(?:have|has|operate|operates|own|owns|include|includes|comprise|comprises)\b", sentence, re.I):
                topic = "Operating resources"
            elif re.search(r"\b(?:family.owned|family operated|founded|established|generations?|years?['’]? (?:of )?(?:industry )?experience)\b", sentence, re.I):
                topic = "History and ownership"
            elif re.search(r"\b(?:across|throughout|based in|located in|cover(?:s)?|regions?|nationwide|mostly in|areas? of)\b", sentence, re.I):
                topic = "Activities and operating footprint"
            elif re.search(r"\b(?:provides?|offers?|speciali[sz]es?|manufactures?|produces?|suppl(?:y|ies)|distributes?|designs?|develops?|installs?|delivers?|sells?|serves?|services include)\b", sentence, re.I):
                topic = "Products, services and customers"
            if not topic:
                continue
            adapted = _adapt(sentence, company_name)
            if not adapted:
                continue
            # Retain attribution instead of promoting a website claim to verified fact.
            fact = {"topic": topic, "text": adapted, "source_url": record["url"],
                    "source_title": record.get("title", "Company website"),
                    "source_text": original, "retrieved_at": record.get("retrieved_at", "")}
            priority = -1 if topic == "History and ownership" else (0 if re.search(r"/(?:about|company|our-story|who-we-are)", record["url"], re.I) else 1)
            candidates.append((priority, fact))

    chosen: list[dict[str, str]] = []
    per_topic: dict[str, int] = {}
    per_source_words: dict[str, int] = {}
    for _, fact in sorted(candidates, key=lambda item: item[0]):
        topic, url = fact["topic"], fact["source_url"]
        words = set(re.findall(r"[a-z]{3,}", fact["text"].lower()))
        duplicate = any(len(words & prior) / max(1, min(len(words), len(prior))) > .72 for prior in (
            set(re.findall(r"[a-z]{3,}", item["text"].lower())) for item in chosen
        ))
        count = len(fact["source_text"].split())
        if duplicate or per_topic.get(topic, 0) >= (2 if topic in {"Products, services and customers", "History and ownership"} else 1) or per_source_words.get(url, 0) + count > 150:
            continue
        chosen.append(fact)
        per_topic[topic] = per_topic.get(topic, 0) + 1
        per_source_words[url] = per_source_words.get(url, 0) + count
        if len(chosen) == 5:
            break
    return chosen


def render_client_background(brief: dict, *, company_name: str, report_type: str) -> str:
    facts = brief.get("client_background") or []
    if not facts:
        return str(brief.get("company_summary") or "No website background was available.")
    paragraphs = [f"The following background for {company_name} reflects the company's published website information."]
    for topic in dict.fromkeys(fact["topic"] for fact in facts):
        group = [fact for fact in facts if fact["topic"] == topic]
        text = " ".join(fact["text"] for fact in group)
        urls = list(dict.fromkeys(fact["source_url"] for fact in group))
        citations = "Sources: " + "; ".join(urls)
        paragraphs.append(f"## {topic}\n{text} {citations}")
    topics = {fact["topic"] for fact in facts}
    implications = []
    if "History and ownership" in topics:
        implications.append("Confirm the current ownership and management roles, including whether customer relationships depend on particular owners or employees.")
    if "Operating resources" in topics:
        implications.append("Reconcile the operating resources described on the website to the asset register, leases and replacement expenditure requirements.")
    if topics & {"Activities and operating footprint", "Products, services and customers"}:
        implications.append("Obtain revenue and margin splits by service or product, customer and operating area to assess the activities described on the website against the accounts.")
    if report_type == "valuation_advisory":
        implications.append("These checks inform maintainable earnings, reinvestment and business continuity; the website description alone does not justify a valuation premium or change the financial calculations.")
        heading = "Relevance to the valuation"
    else:
        implications.append("Assess repayment from evidenced operating cash flow and confirm contracts and asset security separately; advertised services do not establish contracted revenue or available collateral.")
        heading = "Relevance to the credit assessment"
    paragraphs.append(f"## {heading}\n" + " ".join(implications))
    return "\n\n".join(paragraphs)
