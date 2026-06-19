"""
excel_reader.py
Reads products.xlsx and exposes helper methods used by the LLM handler.
"""
import os
import pandas as pd
from typing import Any


class ExcelReader:
    def __init__(self, filepath: str = "data/products.xlsx"):
        self.filepath = filepath
        self._df: pd.DataFrame | None = None
        self._load()

    # ------------------------------------------------------------------ #
    # Internal                                                             #
    # ------------------------------------------------------------------ #
    def _load(self) -> None:
        if not os.path.exists(self.filepath):
            raise FileNotFoundError(
                f"Excel file not found at '{self.filepath}'. "
                "Run  python create_data.py  first."
            )
        self._df = pd.read_excel(self.filepath, engine="openpyxl")
        # Normalise column names
        self._df.columns = [c.strip() for c in self._df.columns]

    def reload(self) -> None:
        """Force a fresh read from disk (call after the file is updated)."""
        self._load()

    # ------------------------------------------------------------------ #
    # Public helpers                                                       #
    # ------------------------------------------------------------------ #
    def get_all_data(self) -> list[dict]:
        """Return all rows as a list of dicts (JSON-serialisable)."""
        df = self._df.copy()
        # Convert Price column to plain int so it serialises correctly
        price_col = next((c for c in df.columns if "Price" in c), None)
        if price_col:
            df[price_col] = df[price_col].fillna(0).astype(int)
        return df.where(df.notna(), None).to_dict(orient="records")

    def get_stats(self) -> dict:
        df = self._df
        stock_col = next((c for c in df.columns if "Stock" in c), None)
        price_col = next((c for c in df.columns if "Price" in c), None)
        cat_col   = next((c for c in df.columns if "Category" in c), None)

        stats: dict[str, Any] = {"total_products": len(df)}
        if stock_col:
            counts = df[stock_col].value_counts().to_dict()
            stats["stock_summary"] = counts
        if price_col:
            stats["avg_price"] = int(df[price_col].mean())
            stats["min_price"] = int(df[price_col].min())
            stats["max_price"] = int(df[price_col].max())
        if cat_col:
            stats["categories"] = df[cat_col].unique().tolist()

        return stats

    def to_llm_context(self) -> str:
        """
        Convert the entire sheet to a compact text block that can be injected
        into an LLM system prompt.
        """
        rows = self.get_all_data()
        lines = ["PRODUCT CATALOG (use this data to answer customer questions):\n"]
        for r in rows:
            sku   = r.get("SKU", "")
            name  = r.get("Product Name", "")
            cat   = r.get("Category", "")
            price = r.get("Price (INR)", 0)
            stock = r.get("Stock Status", "")
            desc  = r.get("Description", "")
            rating= r.get("Rating", "")
            lines.append(
                f"• [{sku}] {name} | Category: {cat} | Price: ₹{price:,} "
                f"| {stock} | Rating: {rating}/5\n  Details: {desc}"
            )
        return "\n".join(lines)
