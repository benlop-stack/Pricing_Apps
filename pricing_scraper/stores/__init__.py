"""Store scraper modules."""

from pricing_scraper.stores.ace_hardware import AceHardwareScraper

STORE_REGISTRY: dict[str, type] = {
    "ace": AceHardwareScraper,
}


def get_store(name: str) -> type:
    """Get a store scraper class by name."""
    key = name.lower().strip()
    if key not in STORE_REGISTRY:
        available = ", ".join(STORE_REGISTRY.keys())
        raise ValueError(f"Unknown store '{name}'. Available: {available}")
    return STORE_REGISTRY[key]


def list_stores() -> list[str]:
    """Return a list of available store names."""
    return list(STORE_REGISTRY.keys())
