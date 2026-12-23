import hashlib

import pytest
from openpyxl import Workbook

from scripts.audit_market_bfd import audit_bfd


def test_bfd_audit_checks_source_vintage_and_observations(tmp_path):
    periods = ["Sep 24", "Dec 24", "Mar 25", "Jun 25", "Sep 25", "Dec 25", "Mar 26", "Jun 26", "Sep 26"]
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Table 2"
    for i, period in enumerate(periods):
        month, year = period.split()
        sheet.cell(5, 4 + 2 * i, str(2000 + int(year)) if i in (0, 2, 6) else None)
        sheet.cell(6, 4 + 2 * i, month)
    direct = [f"SF1TEST{i}CS" for i in range(7)]
    components = [f"SF1CC{i}CS" for i in range(1, 10)]
    for row, identifier in enumerate(direct + components, 8):
        sheet.cell(row, 3, identifier)
        for i in range(9):
            sheet.cell(row, 4 + 2 * i, i + 10 if identifier in direct else 1)
    path = tmp_path / "bfd.xlsx"
    workbook.save(path)
    scales = {f"sector{i}": {"series_reference": "BDCQ." + identifier,
               "series": [{"period": period, "value": j + 10} for j, period in enumerate(periods)]}
              for i, identifier in enumerate(direct)}
    scales["manufacturing"] = {"series": [{"period": period, "value": 20 if i == 8 else 9}
                                           for i, period in enumerate(periods)]}
    snapshot = {"snapshot_id": "fixture", "sector_scale": scales, "source_audit": {
        "official_bfd_workbook_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "manufacturing_component_series_identifiers": ["BDCQ." + item for item in components],
        "manufacturing_latest_component_sum_nzd_m": 9,
        "manufacturing_release_at_a_glance_total_nzd_m": 20,
    }}
    assert audit_bfd(snapshot, path, 20)["sector_observations_matched"] == 72
    with pytest.raises(ValueError, match="Published manufacturing total"):
        audit_bfd(snapshot, path, 19)
    scales["sector0"]["series"][0]["value"] += 1
    with pytest.raises(ValueError, match="sector0 Sep 24"):
        audit_bfd(snapshot, path, 20)
    snapshot["source_audit"]["official_bfd_workbook_sha256"] = "wrong"
    with pytest.raises(ValueError, match="SHA-256"):
        audit_bfd(snapshot, path, 20)
