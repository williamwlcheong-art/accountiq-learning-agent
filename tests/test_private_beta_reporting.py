"""Report evidence must preserve the source beta independently of AI prose."""
from datetime import date
import pytest
from private_company_beta import resolve_private_beta
from private_beta_reporting import attach_private_beta_disclosure, beta_source_rows
from valuation import compute_private_company_discount_rates, build_wacc_assumptions_table
from report_rendering import wacc_build_visual, valuation_reader_guidance


@pytest.mark.parametrize('debt_to_equity', [0, .4])
def test_report_replaces_generated_beta_with_source_and_discloses_financing_basis(debt_to_equity):
    beta = resolve_private_beta(industry_sector='General SME', business_description='We operate a collision repair workshop.', valuation_date=date(2026, 10, 2))
    rates = compute_private_company_discount_rates(risk_free_rate=4, total_unlevered_beta=beta['total_unlevered_beta'], erp=5.5,
        target_debt_to_equity=debt_to_equity, cost_of_debt_pct=8 if debt_to_equity else None)
    table = build_wacc_assumptions_table(risk_free_rate=4, industry_beta=beta['total_unlevered_beta'], erp=5.5,
        private_discount=rates, illiquidity_discount=.1, wacc_by_valuation_scenario_pct={})
    content = {
        'wacc_assumptions': {'narrative': 'Use beta 1', 'table': {'headers': [], 'rows': []}},
        'market_position': {'narrative': 'The profile uses the broad General SME context.'},
    }
    attach_private_beta_disclosure(content, {'private_beta': beta, 'private_discount': rates, 'wacc_assumptions_table': table}, 'evidence')
    section = content['wacc_assumptions']
    assert section['table'] == table
    assert 'Industry Averages!F22' in section['narrative']
    assert 'model assumptions' in section['narrative']
    assert 'General SME” does not determine the beta' in content['market_position']['narrative']
    assert 'classified by the subject\'s operating activity as Business & Consumer Services' in content['market_position']['narrative']
    assert len(section['industry_constituents_table']['rows']) == 60
    assert len(section['peer_activity_table']['rows']) == 2
    assert {'ASX:AMA', 'TSX:BYD'} <= {row[1] for row in section['industry_constituents_table']['rows']}
    assert len(beta_source_rows(beta)) == 4
    if debt_to_equity:
        assert 'weighted at 71.43%' in section['narrative']
        assert 'No target market-value capital structure' not in section['narrative']
        visual = wacc_build_visual(content)
        assert visual[1]["financed"] is True
        assert visual[1]["weighted_equity_label"] and visual[1]["weighted_debt_label"]
        assert "beta_adjusted_premium_label" not in visual[1]
    else:
        assert 'all-equity operating valuation basis' in section['narrative']
        visual = wacc_build_visual(content)
        assert visual[1]['wacc_label'] == '19.86%'
        assert visual[1]['rate_label'] == 'Mid unlevered return'
        _, rows = valuation_reader_guidance(content, 'wacc_assumptions')
        assert any(label == 'Mid valuation discount rate' and value == '19.86%' for label, value, _ in rows)


@pytest.mark.parametrize("method", [
    "user-selected published industry", "explicit published industry", "reviewed published industry selection",
])
def test_selected_industry_is_not_reported_as_an_automatic_or_independent_review(method):
    beta = resolve_private_beta(
        industry_sector='Trucking',
        business_description='Vehicle towing, roadside recovery and secure storage.',
        valuation_date=date(2026, 10, 15),
        require_exact_industry=True,
    )
    beta['selection_method'] = method
    beta['user_selection_rationale'] = 'The business primarily provides vehicle recovery.'
    rates = compute_private_company_discount_rates(
        risk_free_rate=4,
        total_unlevered_beta=beta['total_unlevered_beta'],
        erp=5.5,
    )
    table = build_wacc_assumptions_table(
        risk_free_rate=4,
        industry_beta=beta['total_unlevered_beta'],
        erp=5.5,
        private_discount=rates,
        illiquidity_discount=.1,
        wacc_by_valuation_scenario_pct={},
    )
    content = {
        'wacc_assumptions': {'narrative': '', 'table': {'headers': [], 'rows': []}},
        'market_position': {'narrative': (
            'The report treats Towing And Recovery Limited as operating in General SME in New Zealand. '
            'The business provides vehicle towing and recovery.'
        )},
    }

    attach_private_beta_disclosure(
        content,
        {'private_beta': beta, 'private_discount': rates, 'wacc_assumptions_table': table},
        'evidence',
    )

    narrative = content['wacc_assumptions']['narrative']
    market_position = content['market_position']['narrative']
    peer_table = content['wacc_assumptions']['peer_activity_table']
    assert beta['industry'] == 'Trucking'
    assert beta['total_unlevered_beta'] == pytest.approx(2.4403108211892195)
    assert "The published industry 'Trucking' was selected as a broad proxy" in narrative
    assert "selection has not been independently verified" in narrative
    assert 'account user supplied this reason: The business primarily provides vehicle recovery.' in narrative
    assert "A reviewer selected" not in narrative
    assert 'Public sources describe 4 of the 4 listed regional cohort members' in narrative
    assert 'do not establish which companies or returns entered Damodaran\'s regression' in narrative
    assert peer_table['headers'][0] == 'Listed cohort member activity context'
    assert len(peer_table['rows']) == 4
    member_text = ' '.join(' '.join(row) for row in peer_table['rows'])
    assert 'Moving and home-services activity is not a close operating match' in member_text
    assert 'after the January beta snapshot' in member_text
    assert len(beta_source_rows(beta)) == 7
    assert "published Damodaran industry 'Trucking' was selected as a broad proxy" in market_position
    assert "requires independent review" in market_position
    assert 'requires independent review of its fit' in market_position
    assert 'The profile uses General SME as a broad category label' in market_position
    assert 'report treats Towing And Recovery Limited as operating in General SME' not in market_position
    assert 'classified by the subject\'s operating activity as Trucking' not in market_position
    assert 'management-confirmed' not in narrative


def test_explicit_industry_selection_researches_available_indname_cohort_members():
    beta = resolve_private_beta(
        industry_sector='Trucking',
        valuation_date=date(2026, 10, 15),
        require_exact_industry=True,
    )

    assert beta['total_unlevered_beta'] == pytest.approx(2.4403108211892195)
    assert beta['source_firm_count'] == beta['constituent_count'] == 4
    assert {peer['ticker'] for peer in beta['relevant_peers']} == {
        'ASX:LAU', 'TSXV:MBO', 'TSX:MTL', 'TSX:TFII',
    }
    mobio = next(peer for peer in beta['relevant_peers'] if peer['ticker'] == 'TSXV:MBO')
    assert len(mobio['evidence_sources']) == 2
    assert 'after the January beta snapshot' in mobio['activity_summary']


def test_peer_activity_research_respects_historical_valuation_date():
    beta = resolve_private_beta(
        industry_sector='Trucking',
        valuation_date=date(2026, 1, 15),
        require_exact_industry=True,
    )

    peers = {peer['ticker']: peer for peer in beta['relevant_peers']}
    assert set(peers) == {'ASX:LAU', 'TSXV:MBO', 'TSX:MTL'}
    mobio = peers['TSXV:MBO']
    assert 'local moving franchises' in mobio['activity_summary']
    assert 'August 2026' not in mobio['activity_summary']
    assert all(
        date.fromisoformat(source['published_date']) <= date(2026, 1, 15)
        for peer in peers.values()
        for source in peer['evidence_sources']
    )


def test_fencing_report_connects_beta_classification_to_website_and_keeps_peer_source_table_compact():
    website = {
        'url': 'https://barakatcontractors.co.nz/',
        'title': 'Barakat Contractors',
        'source_type': 'company website',
        'status': 'retrieved',
        'excerpt': (
            'We are a leading fencing company specialising in rural and security fencing. '
            'Our fencing installations are completed by our own tradespeople.'
        ),
    }
    beta = resolve_private_beta(
        industry_sector='General SME',
        evidence_sources=[website],
        valuation_date=date(2026, 10, 2),
    )
    rates = compute_private_company_discount_rates(
        risk_free_rate=4,
        total_unlevered_beta=beta['total_unlevered_beta'],
        erp=5.5,
    )
    table = build_wacc_assumptions_table(
        risk_free_rate=4,
        industry_beta=beta['total_unlevered_beta'],
        erp=5.5,
        private_discount=rates,
        illiquidity_discount=.1,
        wacc_by_valuation_scenario_pct={},
    )
    content = {
        'wacc_assumptions': {'narrative': 'Use beta 1', 'table': {'headers': [], 'rows': []}},
        'market_position': {'narrative': 'The profile uses the broad General SME context.'},
    }
    attach_private_beta_disclosure(
        content,
        {'private_beta': beta, 'private_discount': rates, 'wacc_assumptions_table': table},
        'evidence',
    )

    section = content['wacc_assumptions']
    assert beta['industry'] == 'Engineering/Construction'
    assert 'fencing company operations and regional installations' in section['narrative']
    assert 'full source link in Sources and References' in section['narrative']
    assert 'General SME” does not determine the beta' in content['market_position']['narrative']
    assert 'classified by the subject\'s operating activity as Engineering/Construction' in content['market_position']['narrative']
    assert all('https://' not in row[2] for row in section['peer_activity_table']['rows'])
    assert all('full URL in Sources and References' in row[2] for row in section['peer_activity_table']['rows'])
    evidence_row = next(row for row in beta_source_rows(beta) if row[1] == website['url'])
    assert 'We are a leading fencing company specialising in rural and security fencing.' in evidence_row[2]
    assert 'Our fencing installations are completed by our own tradespeople.' in evidence_row[2]
