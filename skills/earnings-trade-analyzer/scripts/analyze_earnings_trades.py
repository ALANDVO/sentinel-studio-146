#!/usr/bin/env python3
"""
Earnings trade analyzer — contract-tested consumer.

Reads FMP earnings data and filters candidates based on EPS surprise threshold.
Zero-result outcomes explicitly carry a ZERO_RESULT_REASON code.
"""

import json
import sys
from pathlib import Path

from scripts.fmp_client.earnings_contract import CONTRACT as EARNINGS_CONTRACT, validate_contract as validate_earnings_contract

# Fixture path: 3 parents up from this script's directory = repo root
_FIXTURE_PATH = Path(__file__).resolve().parents[3] / "scripts" / "fmp_client" / "earnings_fixture.jsonl"

ZERO_RESULT_REASON = None


def load_fixture() -> list[dict]:
    """Load recorded FMP fixture data (one JSON object per line)."""
    records = []
    with open(_FIXTURE_PATH, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def check_contract(data: dict) -> tuple[bool, str | None]:
    """
    Validate data against the earnings contract.
    Returns (ok, reason_code).
    ok=True means validation passed.
    ok=False means validation failed with reason_code.
    """
    global ZERO_RESULT_REASON
    ok, reason = validate_earnings_contract(data, EARNINGS_CONTRACT)
    if ok is None:
        # Validation passed
        return True, None
    if not ok:
        ZERO_RESULT_REASON = reason
        return False, reason
    # ok is True
    return True, None


def analyze(eps_threshold: float = 3.0, *, data: list[dict] | None = None) -> tuple[list[dict], str | None]:
    """
    Filter earnings candidates where |surprisePct| >= eps_threshold.
    Returns (filtered_list, reason_code).
    If data is None, loads from fixture.
    The eps_threshold is a keyword-only argument to avoid ambiguity with data list.
    """
    global ZERO_RESULT_REASON
    if data is None:
        earnings = load_fixture()
    else:
        earnings = data

    if not earnings:
        ZERO_RESULT_REASON = "no_earnings_data"
        return [], "no_earnings_data"

    # Contract validation first — use earnings-specific contract
    for record in earnings:
        ok, _ = check_contract(record)
        if not ok:
            # Provider field drift detected — consumer would silently filter 100%
            ZERO_RESULT_REASON = "provider_field_drift"
            return [], "provider_field_drift"

    # Filter by EPS surprise threshold
    candidates = [
        r for r in earnings
        if r.get("surprisePct", 0) is not None and abs(r["surprisePct"]) >= eps_threshold
    ]

    if not candidates:
        ZERO_RESULT_REASON = "all_filtered_by_threshold"
        return [], "all_filtered_by_threshold"

    ZERO_RESULT_REASON = None
    return candidates, None


def main():
    candidates, reason = analyze()  # uses fixture data, eps_threshold=3.0 default

    if reason:
        print(f"ZERO_RESULT_REASON={reason}", file=sys.stderr)

    # Output candidates as JSON
    print(json.dumps({"candidates": candidates, "reason": reason}), file=sys.stdout)
    sys.exit(0 if not reason else 2)


if __name__ == "__main__":
    main()
