"""
Contract test for earnings-trade-analyzer.

These tests MUST fail when a provider field is renamed or changes type,
even if the HTTP request succeeds. They validate against sanitized fixtures.
"""

import json
import pytest
from pathlib import Path
from scripts.fmp_client.earnings_contract import CONTRACT as EARNINGS_CONTRACT, validate_contract as validate_earnings_contract

# Fixture is at repo-root level: scripts/fmp_client/earnings_fixture.jsonl
FIXTURE_PATH = Path("/var/lib/alan-portfolio/workspaces/alan/sentinel-studio-146/scripts/fmp_client/earnings_fixture.jsonl")


def _load_fixture_records(path: Path) -> list[dict]:
    """Load fixture records, one JSON object per line."""
    records = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def test_renamed_field_fails_contract():
    """If a provider renames 'surprisePct' to 'surprise_pct', the contract must fail."""
    record = {"date": "2024-03-31", "eps": 2.14, "surprise_pct": 5.7}  # renamed field
    ok, reason = validate_earnings_contract(record, EARNINGS_CONTRACT)
    assert not ok, "Renamed field should cause contract failure"


def test_empty_earnings_fixture_has_candidates():
    """When fixture data has records passing the EPS threshold, candidates are returned."""
    from analyze_earnings_trades import analyze, ZERO_RESULT_REASON

    import analyze_earnings_trades as ata
    original = ata.ZERO_RESULT_REASON

    try:
        ata.ZERO_RESULT_REASON = None
        result, reason = analyze()  # use fixture data, eps_threshold=3.0 default
        # Fixture has 3 records: surprisePct 5.7, 3.2, -1.2; threshold 3.0
        # 5.7 and 3.2 pass, -1.2 doesn't → 2 candidates, no reason
        assert ata.ZERO_RESULT_REASON is None, (
            f"Expected None (candidates found), got '{ata.ZERO_RESULT_REASON}'"
        )
        assert len(result) == 2, f"Expected 2 candidates, got {len(result)}"
    finally:
        ata.ZERO_RESULT_REASON = original


def test_all_filtered_has_reason():
    """When all rows are filtered by threshold, a reason code must be emitted."""
    from analyze_earnings_trades import analyze, ZERO_RESULT_REASON

    import analyze_earnings_trades as ata
    original = ata.ZERO_RESULT_REASON

    try:
        ata.ZERO_RESULT_REASON = None
        # Pass data as keyword arg
        result, reason = analyze(eps_threshold=3.0, data=[{"date": "2024-03-31", "eps": 2.14, "surprisePct": 1.0}])  # below threshold
        assert ata.ZERO_RESULT_REASON == "all_filtered_by_threshold", (
            f"Expected 'all_filtered_by_threshold', got '{ata.ZERO_RESULT_REASON}'"
        )
        assert result == [], f"Expected empty list, got {result}"
    finally:
        ata.ZERO_RESULT_REASON = original


def test_provider_field_drift_detected():
    """When a required field is missing/renamed, reason must be 'provider_field_drift'."""
    from analyze_earnings_trades import analyze, ZERO_RESULT_REASON

    import analyze_earnings_trades as ata
    original = ata.ZERO_RESULT_REASON

    try:
        ata.ZERO_RESULT_REASON = None
        # Pass data as keyword arg - missing surprisePct (now required)
        result, reason = analyze(eps_threshold=3.0, data=[{"date": "2024-03-31", "eps": 2.14}])
        assert ata.ZERO_RESULT_REASON == "provider_field_drift", (
            f"Expected 'provider_field_drift', got '{ata.ZERO_RESULT_REASON}'"
        )
        assert result == [], f"Expected empty list, got {result}"
    finally:
        ata.ZERO_RESULT_REASON = original


def test_missing_required_field_drift():
    """When 'eps' is missing, reason must be 'provider_field_drift'."""
    from analyze_earnings_trades import analyze, ZERO_RESULT_REASON

    import analyze_earnings_trades as ata
    original = ata.ZERO_RESULT_REASON

    try:
        ata.ZERO_RESULT_REASON = None
        # Pass data as keyword arg - missing eps
        result, reason = analyze(eps_threshold=3.0, data=[{"date": "2024-03-31"}])
        assert ata.ZERO_RESULT_REASON == "provider_field_drift", (
            f"Expected 'provider_field_drift', got '{ata.ZERO_RESULT_REASON}'"
        )
        assert result == [], f"Expected empty list, got {result}"
    finally:
        ata.ZERO_RESULT_REASON = original

def test_type_mismatch_eps_fails_contract():
    """If a provider sends eps as a string instead of a number, the contract must fail."""
    record = {"date": "2024-03-31", "eps": "2.14", "surprisePct": 5.7}  # eps as string
    ok, reason = validate_earnings_contract(record, EARNINGS_CONTRACT)
    assert not ok, f"Type mismatch should cause contract failure, got ok={ok}, reason={reason}"


def test_type_mismatch_surprisePct_fails_contract():
    """If a provider sends surprisePct as a string instead of a number, the contract must fail."""
    record = {"date": "2024-03-31", "eps": 2.14, "surprisePct": "5.7"}  # surprisePct as string
    ok, reason = validate_earnings_contract(record, EARNINGS_CONTRACT)
    assert not ok, f"Type mismatch should cause contract failure, got ok={ok}, reason={reason}"


def test_empty_fixture_has_reason():
    "When fixture data is empty, a zero-result reason code must be emitted."
    from analyze_earnings_trades import analyze, ZERO_RESULT_REASON
    import analyze_earnings_trades as ata
    original = ata.ZERO_RESULT_REASON
    fixture_path = Path("/var/lib/alan-portfolio/workspaces/alan/sentinel-studio-146/scripts/fmp_client/earnings_fixture.jsonl")
    try:
        with open(fixture_path, "r") as f:
            original_content = f.read()
        with open(fixture_path, "w") as f:
            f.write("")
        ata.ZERO_RESULT_REASON = None
        result, reason = analyze()
        assert reason == "no_earnings_data", f"Expected no_earnings_data, got {reason!r}"
        assert len(result) == 0, f"Expected 0 candidates, got {len(result)}"
        assert ata.ZERO_RESULT_REASON == "no_earnings_data", f"Expected ZERO_RESULT_REASON=no_earnings_data, got {ata.ZERO_RESULT_REASON!r}"
    finally:
        with open(fixture_path, "w") as f:
            f.write(original_content)
        ata.ZERO_RESULT_REASON = original

