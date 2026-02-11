"""Ace Hardware website scraper."""

import re

from bs4 import BeautifulSoup
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout, Error as PlaywrightError

from pricing_scraper.engine import ScrapingEngine
from pricing_scraper.models import Product
from pricing_scraper.stores.base import BaseStoreScraper


class AceHardwareScraper(BaseStoreScraper):
    """Scraper for acehardware.com product search."""

    SEARCH_URL = "https://www.acehardware.com/search?query={query}"

    def __init__(self, engine: ScrapingEngine):
        super().__init__(engine)

    @property
    def store_name(self) -> str:
        return "Ace Hardware"

    @property
    def base_url(self) -> str:
        return "https://www.acehardware.com"

    async def search_products(self, query: str, max_results: int = 20) -> list[Product]:
        """Search Ace Hardware for products matching the query."""
        url = self.SEARCH_URL.format(query=query.replace(" ", "+"))
        products: list[Product] = []

        async with self.engine.new_page() as page:
            page: Page
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            except (PlaywrightTimeout, PlaywrightError):
                return products

            # Wait for product grid to appear
            await self.engine.random_delay(2.0, 4.0)

            # Scroll down to trigger lazy-loaded content
            await self._scroll_page(page)

            html = await page.content()
            products = self._parse_search_results(html, max_results)

        return products

    async def _scroll_page(self, page: Page, scrolls: int = 3) -> None:
        """Scroll the page incrementally to trigger lazy loading."""
        for _ in range(scrolls):
            await page.evaluate("window.scrollBy(0, window.innerHeight)")
            await self.engine.random_delay(0.5, 1.5)

    def _parse_search_results(self, html: str, max_results: int) -> list[Product]:
        """Parse products from search results HTML."""
        soup = BeautifulSoup(html, "html.parser")
        products: list[Product] = []

        # Ace Hardware uses multiple possible selectors for product cards
        product_cards = (
            soup.select("[data-testid='product-card']")
            or soup.select(".product-card")
            or soup.select(".product-listing__item")
            or soup.select("[class*='ProductCard']")
            or soup.select(".search-results .product")
        )

        for card in product_cards[:max_results]:
            product = self._parse_card(card)
            if product:
                products.append(product)

        # Fallback: look for structured data (JSON-LD)
        if not products:
            products = self._parse_json_ld(soup, max_results)

        return products

    def _parse_card(self, card) -> Product | None:
        """Extract product info from a single card element."""
        # Product name
        name_el = (
            card.select_one("[data-testid='product-name']")
            or card.select_one(".product-card__title")
            or card.select_one("h3")
            or card.select_one("h2")
            or card.select_one("[class*='name']")
            or card.select_one("[class*='title']")
            or card.select_one("a")
        )
        name = name_el.get_text(strip=True) if name_el else None
        if not name:
            return None

        # Product URL
        link_el = card.select_one("a[href]")
        url = ""
        if link_el:
            href = link_el.get("href", "")
            url = href if href.startswith("http") else f"{self.base_url}{href}"

        # Price
        price = self._extract_price(card)

        # Original / strikethrough price
        original_price = self._extract_original_price(card)

        # Image
        img_el = card.select_one("img")
        image_url = img_el.get("src", "") if img_el else ""

        # Brand
        brand_el = card.select_one("[class*='brand']") or card.select_one("[class*='Brand']")
        brand = brand_el.get_text(strip=True) if brand_el else ""

        return Product(
            name=name,
            price=price,
            url=url,
            store=self.store_name,
            brand=brand,
            image_url=image_url,
            original_price=original_price,
        )

    def _extract_price(self, card) -> float | None:
        """Extract the current price from a card."""
        price_selectors = [
            "[data-testid='product-price']",
            ".product-card__price",
            "[class*='salePrice']",
            "[class*='sale-price']",
            "[class*='current-price']",
            "[class*='Price'] span",
            ".price",
        ]
        for sel in price_selectors:
            el = card.select_one(sel)
            if el:
                return self._parse_price_text(el.get_text())
        # Fallback: search all text for a dollar amount
        text = card.get_text()
        return self._parse_price_text(text)

    def _extract_original_price(self, card) -> float | None:
        """Extract the original/was price (strikethrough) from a card."""
        orig_selectors = [
            "[class*='wasPrice']",
            "[class*='was-price']",
            "[class*='original-price']",
            "[class*='listPrice']",
            "s",
            "del",
        ]
        for sel in orig_selectors:
            el = card.select_one(sel)
            if el:
                return self._parse_price_text(el.get_text())
        return None

    @staticmethod
    def _parse_price_text(text: str) -> float | None:
        """Pull the first dollar amount out of a text string."""
        match = re.search(r"\$\s*([\d,]+\.?\d*)", text)
        if match:
            return float(match.group(1).replace(",", ""))
        return None

    def _parse_json_ld(self, soup, max_results: int) -> list[Product]:
        """Fallback: extract products from JSON-LD structured data."""
        import json

        products: list[Product] = []
        for script in soup.select('script[type="application/ld+json"]'):
            try:
                data = json.loads(script.string or "")
            except (json.JSONDecodeError, TypeError):
                continue

            items = []
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                if data.get("@type") == "Product":
                    items = [data]
                elif "itemListElement" in data:
                    items = [i.get("item", i) for i in data["itemListElement"]]

            for item in items[:max_results - len(products)]:
                if not isinstance(item, dict):
                    continue
                name = item.get("name")
                if not name:
                    continue

                price = None
                offers = item.get("offers", {})
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                if isinstance(offers, dict):
                    price = offers.get("price")
                    if price is not None:
                        price = float(price)

                products.append(
                    Product(
                        name=name,
                        price=price,
                        url=item.get("url", ""),
                        store=self.store_name,
                        brand=item.get("brand", {}).get("name", "") if isinstance(item.get("brand"), dict) else str(item.get("brand", "")),
                        image_url=item.get("image", ""),
                    )
                )
                if len(products) >= max_results:
                    break
        return products
