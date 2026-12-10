"""FMP Historical Price EOD contract definition and validator."""

# Versioned contract: required/optional fields, types, nullability, tier differences.
# Consumers MUST validate against this contract; a field rename or type change
# causes an explicit ZERO_RESULT_REASON even though the HTTP request succeeds.

CONTRACT = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "FMP Historical Price EOD Contract",
    "type": "object",
    "required": ["symbol", "date", "open", "high", "low", "close", "volume"],
    "properties": {
        "symbol": {"type": "string"},
        "date": {"type": "string", "format": "date"},
        "open": {"type": "number"},
        "high": {"type": "number"},
        "low": {"type": "number"},
        "close": {"type": "number"},
        "volume": {"type": "integer"},
        "marketCap": {"type": ["number", "null"], "description": "Optional: may be renamed or omitted per tier"},
        "exchangeShortName": {"type": ["string", "null"], "description": "Optional: may be renamed or omitted per tier"},
        "earnings": {
            "type": "array",
            "items": {"$ref": "#/definitions/earnings_fixture"},
            "description": "Optional: may be empty or restructured",
        },
        "error": {
            "type": "string",
            "description": "Present when request fails; overrides all other fields",
        },
        "status": {
            "type": "string",
            "enum": ["ok", "error"],
            "default": "ok",
        },
    },
    "definitions": {
        "earnings_fixture": {
            "type": "object",
            "required": ["date", "eps"],
            "properties": {
                "date": {"type": "string", "format": "date"},
                "eps": {"type": "number"},
                "surprisePct": {"type": ["number", "null"], "description": "Optional: may differ by tier"},
            },
        }
    },
    "tier_differences": {
        "free": {"required": ["symbol", "date", "open", "high", "low", "close", "volume"]},
        "paid": {"required": ["symbol", "date", "open", "high", "low", "close", "volume", "marketCap", "exchangeShortName"]},
    },
}


def validate_contract(data: dict, contract: dict) -> tuple[bool, str | None]:
    """
    Validate data against the contract.
    Returns (ok, reason_code).
    If ok is False, reason describes what failed (renamed field, wrong type, etc.).
    """
    missing = [f for f in contract["required"] if f not in data]
    if missing:
        return False, f"missing_required_fields:{','.join(missing)}"

    # Check for error status
    if data.get("status") == "error":
        return False, "provider_error"

    # Check type constraints on required fields
    for field in contract["required"]:
        if field in data:
            val = data[field]
            expected_type = None
            # Find the type constraint from properties
            prop = contract["properties"].get(field, {})
            if "type" in prop:
                expected_type = prop["type"]
            elif isinstance(prop.get("type"), list):
                expected_type = prop["type"][0]

            if expected_type and expected_type != "object":
                # Simplified type check
                type_ok = (
                    (expected_type == "number" and isinstance(val, (int, float)))
                    or (expected_type == "integer" and isinstance(val, int))
                    or (expected_type == "string" and isinstance(val, str))
                    or (expected_type == "boolean" and isinstance(val, bool))
                )
                if not type_ok:
                    return False, f"type_mismatch:{field}:expected={expected_type},got={type(val).__name__}"

    # Check earnings sub-array if present
    if "earnings" in data:
        if not isinstance(data["earnings"], list):
            return False, "type_mismatch:earnings:expected=list"
        for item in data["earnings"]:
            item_missing = [f for f in contract["definitions"]["earnings_fixture"]["required"] if f not in item]
            if item_missing:
                return False, f"missing_earnings_fields:{','.join(item_missing)}"

    return True, None
