"""Background must vary with the retrieved client, not with example fixtures."""
from client_background import build_client_background, render_client_background
from evidence_research import _extract_page, _company_child_urls


def source(text, **kwargs):
    return {"excerpt": text, "source_type": "company website", "status": "retrieved",
            "url": "https://client.example/about", "title": "About the client", **kwargs}


def test_read_main_body_instead_of_seo_navigation_and_testimonials():
    title, text, links = _extract_page('''<title>North Foods</title>
      <meta name="description" content="The best company ever">
      <nav><a href="/about">Why choose the market leader</a></nav>
      <main><h1>Our business</h1><p>We manufacture <b>frozen meals</b> for hospitals and schools across Otago.</p>
      <p>We operate two production facilities in the South Island.</p></main>
      <div class="customer-testimonials"><p>We supply every hospital in New Zealand.</p></div>
      <footer>We manufacture imaginary products.</footer><script>We own a bank.</script>''')
    assert title == "North Foods"
    assert "frozen meals" in text and "two production facilities" in text
    assert "best company" not in text and "market leader" not in text
    assert "every hospital" not in text and "imaginary" not in text and "bank" not in text
    assert links == ["/about"]


def test_prioritise_about_and_services_over_long_product_paths():
    assert _company_child_urls("https://client.example", [
        "/services/specialist-item", "/news", "/services", "/about-us",
        "https://other.example/about", "/about-us#team",
    ]) == ["https://client.example/about-us", "https://client.example/services"]


def test_unseen_business_gets_its_own_activities_resources_and_source_provenance():
    facts = build_client_background("North Foods Limited", [source(
        "We manufacture frozen meals for hospitals and schools across Otago.\n"
        "We operate two production facilities in the South Island.\n"
        "North Foods is a family owned food manufacturing business established in 1988."
    )])
    assert len(facts) == 3
    assert {f["topic"] for f in facts} == {"Activities and operating footprint", "Operating resources", "History and ownership"}
    valuation = render_client_background({"client_background": facts}, company_name="North Foods Limited", report_type="valuation_advisory")
    credit = render_client_background({"client_background": facts}, company_name="North Foods Limited", report_type="bank_credit_paper")
    assert "frozen meals" in valuation and "two production facilities" in credit
    assert "1988" in valuation and "Otago" in credit
    assert "maintainable earnings" in valuation and "available collateral" in credit
    assert "https://client.example/about" in valuation
    assert all(f["source_text"] and f["source_url"] for f in facts)
    assert "towing" not in valuation and "fencing" not in credit
    assert "We manufacture" not in valuation
    from main import _narrative_to_html
    html = _narrative_to_html(valuation)
    assert "<h3>History and ownership</h3>" in html
    assert "##" not in html and "[Company website]" not in html


def test_no_failed_third_party_or_promotional_claims_become_client_background():
    facts = build_client_background("North Foods Limited", [
        source("We manufacture frozen meals for every hospital across New Zealand.", status="not_retrieved"),
        source("We manufacture construction equipment for customers across Australia.", source_type="management-supplied public source"),
        source("We are the leading food manufacturer and most trusted supplier in New Zealand.\n"
               "We could operate additional facilities if customer demand improves.\n"
               "If the hospital accepts our proposal, we offer meal deliveries throughout Otago.\n"
               "We do not operate any production facilities in Australia."),
    ])
    assert facts == []


def test_adapts_factual_clause_without_turning_conditional_offer_into_operating_fact():
    facts = build_client_background("Example Recovery", [source(
        "We service all areas of Auckland on a 24/7 basis, and if necessary, we can operate overseas.\n"
        "We are passionate about our business, we offer maintenance packages which are perfect for local workshops.\n"
        "We are a local family owned vehicle recovery business who have ten years of experience."
    )])
    text = " ".join(f["text"] for f in facts)
    assert "Auckland on a 24/7 basis" in text
    assert "overseas" not in text and "passionate" not in text and "perfect" not in text
    assert "packages for local workshops" in text


def test_sparse_page_does_not_invent_client_facts():
    facts = build_client_background("Example Limited", [source("Home\nAbout\nContact us for the best service.")])
    assert facts == []


def test_explicit_service_heading_list_is_adapted_with_source_and_stops_at_cta():
    facts = build_client_background("Unseen Workshop Limited", [source(
        "PRECISION ENGINEERING SERVICES\nCNC Milling\nTool Repairs\nMetal Fabrication\n"
        "FIND OUT MORE\nImaginary Service\nWe could operate additional facilities if demand improves."
    )])
    assert len(facts) == 1
    assert facts[0]["text"] == "Advertised services include CNC Milling; Tool Repairs; Metal Fabrication."
    assert facts[0]["source_text"].startswith("PRECISION ENGINEERING SERVICES")
    assert facts[0]["source_url"] == "https://client.example/about"
    assert "Imaginary" not in str(facts)


def test_navigation_and_conditional_service_lists_do_not_become_facts():
    assert build_client_background("Unseen Limited", [source(
        "Services\nHome\nAbout\nProducts\nIf demand improves\nPotential equipment"
    )]) == []
