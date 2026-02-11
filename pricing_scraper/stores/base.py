"""Abstract base class for store scrapers."""

from abc import ABC, abstractmethod

from pricing_scraper.engine import ScrapingEngine
from pricing_scraper.models import Product


class BaseStoreScraper(ABC):
    """Base class that every store scraper must implement.

    To add a new store:
      1. Create a new file in pricing_scraper/stores/
      2. Subclass BaseStoreScraper
      3. Implement `store_name`, `base_url`, and `search_products`
      4. Register it in pricing_scraper/stores/__init__.py
    """

    def __init__(self, engine: ScrapingEngine):
        self.engine = engine

    @property
    @abstractmethod
    def store_name(self) -> str:
        """Human-readable store name (e.g. 'Ace Hardware')."""
        ...

    @property
    @abstractmethod
    def base_url(self) -> str:
        """Store website base URL."""
        ...

    @abstractmethod
    async def search_products(self, query: str, max_results: int = 20) -> list[Product]:
        """Search for products by keyword and return a list of Products."""
        ...
