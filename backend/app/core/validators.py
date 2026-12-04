"""Shared input validators across financial and organization schemas."""

SUPPORTED_CURRENCIES: frozenset[str] = frozenset({"INR"})


def validate_supported_currency(value: str) -> str:
    """Normalize and validate an ISO-4217 currency against supported single-ledger currencies."""
    cleaned = value.strip().upper()
    if not cleaned.isalpha() or len(cleaned) != 3:
        raise ValueError("Currency must be a 3-letter ISO code.")
    if cleaned not in SUPPORTED_CURRENCIES:
        supported = ", ".join(sorted(SUPPORTED_CURRENCIES))
        raise ValueError(f"Unsupported currency '{cleaned}'. Supported currencies: {supported}.")
    return cleaned

