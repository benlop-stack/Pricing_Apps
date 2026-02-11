"""Tests for the pricing scraper - parsing logic (no network needed)."""

import json
from pricing_scraper.models import Product
from pricing_scraper.stores.ace_hardware import AceHardwareScraper
from pricing_scraper.exporters import export_csv, export_json


# --- Sample HTML that mimics a store search results page ---

SAMPLE_HTML_PRODUCT_CARDS = """
<html><body>
<div class="product-card">
  <a href="/product/12345/stanley-hammer">
    <h3>Stanley 16oz Claw Hammer</h3>
  </a>
  <span class="brand">Stanley</span>
  <span class="salePrice">$12.99</span>
  <s>$15.99</s>
  <img src="https://cdn.example.com/hammer.jpg" />
</div>
<div class="product-card">
  <a href="/product/67890/dewalt-drill">
    <h3>DeWalt 20V Cordless Drill</h3>
  </a>
  <span class="brand">DeWalt</span>
  <span class="salePrice">$129.00</span>
  <img src="https://cdn.example.com/drill.jpg" />
</div>
<div class="product-card">
  <a href="/product/11111/gorilla-glue">
    <h3>Gorilla Super Glue 15g</h3>
  </a>
  <span class="brand">Gorilla</span>
  <span class="current-price">$5.49</span>
  <img src="https://cdn.example.com/glue.jpg" />
</div>
</body></html>
"""

SAMPLE_HTML_JSON_LD = """
<html><body>
<script type="application/ld+json">
{
  "@type": "ItemList",
  "itemListElement": [
    {
      "item": {
        "@type": "Product",
        "name": "Makita Impact Driver",
        "url": "https://www.acehardware.com/product/99999",
        "brand": {"name": "Makita"},
        "image": "https://cdn.example.com/impact.jpg",
        "offers": {"price": 89.99}
      }
    }
  ]
}
</script>
</body></html>
"""


def test_parse_product_cards():
    """Parsing product cards from HTML should return correct products."""
    scraper = AceHardwareScraper.__new__(AceHardwareScraper)
    # Manually set base_url needed by _parse_card
    products = scraper._parse_search_results(SAMPLE_HTML_PRODUCT_CARDS, max_results=10)

    assert len(products) == 3

    p1 = products[0]
    assert p1.name == "Stanley 16oz Claw Hammer"
    assert p1.price == 12.99
    assert p1.original_price == 15.99
    assert p1.url == "https://www.acehardware.com/product/12345/stanley-hammer"
    assert p1.brand == "Stanley"
    assert p1.discount_pct is not None
    assert p1.discount_pct > 0

    p2 = products[1]
    assert p2.name == "DeWalt 20V Cordless Drill"
    assert p2.price == 129.00
    assert p2.original_price is None

    p3 = products[2]
    assert p3.name == "Gorilla Super Glue 15g"
    assert p3.price == 5.49


def test_parse_json_ld_fallback():
    """When no product cards exist, JSON-LD structured data should be parsed."""
    scraper = AceHardwareScraper.__new__(AceHardwareScraper)
    products = scraper._parse_search_results(SAMPLE_HTML_JSON_LD, max_results=10)

    assert len(products) == 1
    p = products[0]
    assert p.name == "Makita Impact Driver"
    assert p.price == 89.99
    assert p.brand == "Makita"
    assert p.url == "https://www.acehardware.com/product/99999"


def test_max_results_limit():
    """Should respect max_results parameter."""
    scraper = AceHardwareScraper.__new__(AceHardwareScraper)
    products = scraper._parse_search_results(SAMPLE_HTML_PRODUCT_CARDS, max_results=1)
    assert len(products) == 1


def test_product_model():
    """Product model should calculate discount correctly."""
    p = Product(name="Test", price=80.0, original_price=100.0, store="Test Store")
    assert p.discount_pct == 20.0

    d = p.to_dict()
    assert d["discount_pct"] == 20.0
    assert d["name"] == "Test"

    p_no_disc = Product(name="Test2", price=50.0, store="Test Store")
    assert p_no_disc.discount_pct is None


def test_export_csv(tmp_path):
    """CSV export should create a valid file."""
    products = [
        Product(name="Hammer", price=12.99, store="Ace", brand="Stanley"),
        Product(name="Drill", price=129.00, store="Ace", brand="DeWalt"),
    ]
    path = export_csv(products, tmp_path / "test.csv")
    assert path.exists()
    content = path.read_text()
    assert "Hammer" in content
    assert "12.99" in content
    assert "Drill" in content


def test_export_json(tmp_path):
    """JSON export should create a valid file."""
    products = [
        Product(name="Glue", price=5.49, store="Ace", brand="Gorilla"),
    ]
    path = export_json(products, tmp_path / "test.json")
    assert path.exists()
    data = json.loads(path.read_text())
    assert len(data) == 1
    assert data[0]["name"] == "Glue"
    assert data[0]["price"] == 5.49


def test_price_parser():
    """Price text parsing should handle various formats."""
    parse = AceHardwareScraper._parse_price_text
    assert parse("$12.99") == 12.99
    assert parse("$ 1,299.00") == 1299.00
    assert parse("Price: $5") == 5.0
    assert parse("no price here") is None
    assert parse("") is None
