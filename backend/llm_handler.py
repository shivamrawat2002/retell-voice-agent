"""
llm_handler.py
Handles LLM-powered responses using OpenAI (if key is set)
or a lightweight rule-based fallback.
"""
import os
import re
from backend.excel_reader import ExcelReader


# ------------------------------------------------------------------ #
# Optional OpenAI import                                               #
# ------------------------------------------------------------------ #
try:
    from openai import AsyncOpenAI  # type: ignore
    _OPENAI_AVAILABLE = True
except ImportError:
    _OPENAI_AVAILABLE = False


SYSTEM_PROMPT_TEMPLATE = """You are a friendly and professional product catalog assistant for a tech electronics store.
You have access to the following product catalog data and MUST use it to answer customer questions accurately.

{catalog_context}

GUIDELINES:
- Always answer based on the product data above.
- Be concise and conversational — this is a phone call, so keep answers short and clear.
- When mentioning prices, say them naturally (e.g. "seventy-nine thousand nine hundred rupees" or "₹79,900").
- If a product is "Out of Stock", let the customer know politely and suggest alternatives if any.
- If asked about something not in the catalog, say: "I'm sorry, I don't have information about that product."
- Greet callers warmly and ask how you can help.
- Do NOT make up prices or information not in the catalog.
"""


class LLMHandler:
    def __init__(self, excel_reader: ExcelReader):
        self.excel_reader = excel_reader
        api_key = os.getenv("OPENAI_API_KEY", "")
        self._use_openai = _OPENAI_AVAILABLE and bool(api_key)
        if self._use_openai:
            self._client = AsyncOpenAI(api_key=api_key)
            print("[OK] LLM: OpenAI GPT-4o")
        else:
            print("[WARN] LLM: Fallback rule-based mode (set OPENAI_API_KEY for better responses)")

    # ------------------------------------------------------------------ #
    # Public                                                               #
    # ------------------------------------------------------------------ #
    async def get_response(
        self,
        user_message: str,
        transcript: list[dict],
    ) -> str:
        if self._use_openai:
            return await self._openai_response(user_message, transcript)
        return self._rule_based_response(user_message)

    # ------------------------------------------------------------------ #
    # OpenAI path                                                          #
    # ------------------------------------------------------------------ #
    async def _openai_response(
        self,
        user_message: str,
        transcript: list[dict],
    ) -> str:
        catalog_ctx = self.excel_reader.to_llm_context()
        system_msg  = SYSTEM_PROMPT_TEMPLATE.format(catalog_context=catalog_ctx)

        messages = [{"role": "system", "content": system_msg}]
        # Add conversation history (last 10 turns for context)
        for turn in transcript[-10:]:
            role    = "assistant" if turn.get("role") == "agent" else "user"
            content = turn.get("content", "")
            if content:
                messages.append({"role": role, "content": content})

        resp = await self._client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.4,
            max_tokens=200,
        )
        return resp.choices[0].message.content.strip()

    # ------------------------------------------------------------------ #
    # Fallback rule-based path (no OpenAI key needed)                     #
    # ------------------------------------------------------------------ #
    def _rule_based_response(self, user_message: str) -> str:
        msg   = user_message.lower()
        data  = self.excel_reader.get_all_data()
        stats = self.excel_reader.get_stats()

        # --- Greetings ---
        if any(w in msg for w in ["hello", "hi", "hey", "good morning", "good afternoon"]):
            return (
                "Hello! Welcome to our product store. "
                "I can help you find information about our products including mobiles, laptops, tablets, "
                "headphones, smartwatches, and more. What would you like to know?"
            )

        # --- List categories ---
        if any(w in msg for w in ["categories", "category", "types", "what do you sell", "what products"]):
            cats = stats.get("categories", [])
            return f"We carry products in the following categories: {', '.join(cats)}. Which one interests you?"

        # --- Total products ---
        if any(w in msg for w in ["how many", "total products", "number of products"]):
            return f"We currently have {stats['total_products']} products in our catalog."

        # --- Stock check (general) ---
        if "out of stock" in msg or "not available" in msg:
            oos = [r["Product Name"] for r in data if r.get("Stock Status") == "Out of Stock"]
            if oos:
                return f"The following products are currently out of stock: {', '.join(oos)}."
            return "Great news! All our products are currently in stock."

        if "low stock" in msg:
            low = [r["Product Name"] for r in data if r.get("Stock Status") == "Low Stock"]
            if low:
                return f"These products are running low on stock: {', '.join(low)}. I'd recommend ordering soon."
            return "All products have healthy stock levels right now."

        # --- Price range queries ---
        if "cheap" in msg or "affordable" in msg or "budget" in msg or "low price" in msg:
            sorted_data = sorted(data, key=lambda x: x.get("Price (INR)", 0))
            top3 = sorted_data[:3]
            items = [f"{r['Product Name']} at ₹{r['Price (INR)']:,}" for r in top3]
            return f"Our most affordable options are: {'; '.join(items)}."

        if "expensive" in msg or "premium" in msg or "high end" in msg:
            sorted_data = sorted(data, key=lambda x: x.get("Price (INR)", 0), reverse=True)
            top3 = sorted_data[:3]
            items = [f"{r['Product Name']} at ₹{r['Price (INR)']:,}" for r in top3]
            return f"Our premium offerings are: {'; '.join(items)}."

        # --- Category-based queries ---
        for cat in ["mobile", "laptop", "tablet", "headphone", "earphone", "smartwatch", "television", "camera", "accessori"]:
            if cat in msg:
                filtered = [r for r in data if cat.lower() in r.get("Category", "").lower()]
                if filtered:
                    names = [f"{r['Product Name']} (₹{r['Price (INR)']:,}, {r['Stock Status']})" for r in filtered]
                    cat_display = cat.replace("accessori", "Accessories").title()
                    return f"In the {cat_display} category we have: {'; '.join(names)}."

        # --- Specific product lookup ---
        for row in data:
            product_name = row.get("Product Name", "").lower()
            # Check if any significant word from product name is in the query
            significant_words = [w for w in product_name.split() if len(w) > 2]
            if any(w in msg for w in significant_words):
                stock  = row.get("Stock Status", "unknown")
                price  = row.get("Price (INR)", 0)
                desc   = row.get("Description", "")
                rating = row.get("Rating", "N/A")
                avail  = "is available" if stock == "In Stock" else (
                    "is running low on stock — order soon!" if stock == "Low Stock"
                    else "is currently out of stock"
                )
                return (
                    f"The {row['Product Name']} is priced at ₹{price:,} and {avail}. "
                    f"It has a rating of {rating} out of 5. {desc[:120]}."
                )

        # --- Rating query ---
        if "rating" in msg or "best" in msg or "top rated" in msg:
            sorted_data = sorted(data, key=lambda x: x.get("Rating", 0), reverse=True)
            top3 = sorted_data[:3]
            items = [f"{r['Product Name']} ({r['Rating']}/5)" for r in top3]
            return f"Our highest rated products are: {'; '.join(items)}."

        # --- Default ---
        return (
            "I can help you with product prices, stock availability, categories, and specifications. "
            "Could you please be more specific about which product or category you're interested in?"
        )
