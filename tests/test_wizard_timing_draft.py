import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from wizard_drafts import WizardDraft
from test_wizard_endpoints import _register_and_create_company


def timing_edits():
    return [[{
        "cash_flow_from_operations": "8.33",
        "cash_flow_from_investing": "" if month == 0 else "8.33",
        "cash_flow_from_financing": "8.33",
    } for month in range(12)] for _ in range(3)]


@pytest.mark.parametrize("edits", [
    [], [[{}] * 12] * 3, [[{}] * 11] * 3,
    [[{"cash_flow_from_operations": 8}] * 12] * 3,
])
def test_monthly_edit_draft_rejects_malformed_shapes(edits):
    with pytest.raises(ValidationError):
        WizardDraft(step="report-type", financial_scenario={"monthly_timing_edits": edits})


@pytest.mark.asyncio
async def test_incomplete_monthly_edits_round_trip_without_applying_schedule(client, fresh_all_db):
    company_id = await _register_and_create_company(client, email="timing-draft@example.com")
    edits = timing_edits()
    scenario = {"monthly_timing_edits": edits, "monthly_timing_schedule": None}
    response = await client.put("/wizard/draft", json={
        "step": "report-type", "company_id": company_id, "financial_scenario": scenario,
    })
    assert response.status_code == 200, response.text
    restored = await client.get(f"/wizard/draft?company_id={company_id}")
    assert restored.json()["financial_scenario"] == scenario
    invalid = await client.put("/wizard/draft", json={
        "step": "report-type", "company_id": company_id,
        "financial_scenario": {"monthly_timing_edits": []},
    })
    assert invalid.status_code == 422
    assert (await client.get(f"/wizard/draft?company_id={company_id}")).json()["financial_scenario"] == scenario
