import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from wizard_drafts import WizardDraft
from test_financial_scenario import _scenario_payload
from test_wizard_endpoints import _register_and_create_company


def checkpoint(name="Expansion"):
    return {
        "name": name,
        "basis_signature": "reviewed-source",
        "values": {"revenue_growth_pct": "10"},
        "calculation_payload": _scenario_payload(),
    }


@pytest.mark.parametrize("items", [
    [checkpoint("A"), checkpoint("a")],
    [checkpoint(str(n)) for n in range(4)],
    [{**checkpoint(), "name": " "}],
    [{**checkpoint(), "values": {"growth": "x" * 101}}],
    [{**checkpoint(), "calculation_payload": {"result": {}}}],
    [{**checkpoint(), "result": {}}],
])
def test_invalid_checkpoints_are_rejected(items):
    with pytest.raises(ValidationError):
        WizardDraft(step="report-type", financial_scenario={"checkpoints": items})


@pytest.mark.asyncio
async def test_checkpoints_round_trip_and_invalid_update_preserves_saved_draft(client, fresh_all_db):
    company_id = await _register_and_create_company(client, "checkpoints@example.com")
    scenario = {"checkpoints": [checkpoint(), checkpoint("Conservative")]}
    body = {"step": "report-type", "company_id": company_id, "financial_scenario": scenario}
    assert (await client.put("/wizard/draft", json=body)).status_code == 200
    bad = {**body, "financial_scenario": {"checkpoints": [checkpoint("A"), checkpoint("a")]}}
    assert (await client.put("/wizard/draft", json=bad)).status_code == 422
    saved = await client.get(f"/wizard/draft?company_id={company_id}")
    assert saved.json()["financial_scenario"] == scenario
