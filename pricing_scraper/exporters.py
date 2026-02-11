"""Export scraped products to CSV and JSON files."""

import csv
import json
from pathlib import Path

from pricing_scraper.models import Product

EXPORT_FIELDS = [
    "name",
    "price",
    "currency",
    "original_price",
    "discount_pct",
    "store",
    "brand",
    "sku",
    "url",
    "image_url",
    "in_stock",
    "scraped_at",
]


def export_csv(products: list[Product], path: str | Path) -> Path:
    """Write products to a CSV file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=EXPORT_FIELDS)
        writer.writeheader()
        for p in products:
            row = p.to_dict()
            writer.writerow({k: row.get(k, "") for k in EXPORT_FIELDS})
    return path


def export_json(products: list[Product], path: str | Path) -> Path:
    """Write products to a JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [p.to_dict() for p in products]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    return path
