"""Data models for scraped products."""

from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class Product:
    """A product with pricing information."""

    name: str
    price: float | None
    currency: str = "USD"
    url: str = ""
    store: str = ""
    sku: str = ""
    brand: str = ""
    image_url: str = ""
    in_stock: bool | None = None
    original_price: float | None = None
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def discount_pct(self) -> float | None:
        """Calculate discount percentage if original price exists."""
        if self.original_price and self.price and self.original_price > self.price:
            return round((1 - self.price / self.original_price) * 100, 1)
        return None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        d = asdict(self)
        d["discount_pct"] = self.discount_pct
        return d
