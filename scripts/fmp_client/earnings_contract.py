"""FMP Earnings contract definition and validator.

Used by earnings-consuming skills (e.g. earnings-trade-analyzer).
Validates earnings-specific fields: date, eps, surprisePct.
"""

CONTRACT = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "FMP Earnings Contract",
    "type": "object",
    "required": ["date", "eps", "surprisePct"],
    "properties": {
        "date": {"type": "string", "format": "date"},
        "eps": {"type": "number"},
        "surprisePct": {"type": "number"},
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
    "tier_differences": {
        "free": {"required": ["date", "eps"]},
        "paid": {"required": ["date", "eps", "surprisePct"]},
    },
}


def validate_contract(data: dict, contract: dict = CONTRACT) -> tuple[bool, str | None]:
    """
    Validate data against the earnings contract.
    Returns (ok, reason_code).
    """
    missing = [f for f in contract["required"] if f not in data]
    if missing:
        return False, f"missing_required_fields:{','.join(missing)}"

    if data.get("status") == "error":
        return False, "provider_error"

    # Type checks
    for field in contract["required"]:
        if field in data:
            val = data[field]
            expected_type = None
            prop = contract["properties"].get(field, {})
            if "type" in prop:
                expected_type = prop["type"]
            elif isinstance(prop.get("type"), list):
                expected_type = prop["type"][0]

            if expected_type:
                type_ok = (
                    (expected_type == "number" and isinstance(val, (int, float)))
                    or (expected_type == "integer" and isinstance(val, int))
                    or (expected_type == "string" and isinstance(val, str))
                    or (expected_type == "boolean" and isinstance(val, bool))
                )
                if not type_ok:
                    return False, f"type_mismatch:{field}:expected={expected_type},got={type(val).__name__}"

    return None, None
