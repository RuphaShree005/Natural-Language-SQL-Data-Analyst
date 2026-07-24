"""Turns a natural-language question into structured analytics instructions."""

import json
import os
import re
from typing import Any

from huggingface_hub import InferenceClient


SCHEMA = """
Database schema:
categories(category_id INTEGER, category_name TEXT)
products(product_id INTEGER, product_name TEXT, category_id INTEGER, unit_price REAL)
orders(order_id INTEGER, order_date TEXT YYYY-MM-DD, product_id INTEGER, quantity INTEGER, revenue REAL, region TEXT)

Relationships: products.category_id = categories.category_id; orders.product_id = products.product_id.
Today is 2026-07-23. Only use the three listed tables.
""".strip()


def _demo_plan(question: str) -> dict[str, str]:
    """Free local fallback for the sample questions shown in the UI."""
    normalized = question.lower()
    if "top" in normalized and "categor" in normalized:
        return {
            "sql": """SELECT c.category_name AS category, ROUND(SUM(o.revenue), 2) AS revenue
FROM orders o JOIN products p ON o.product_id = p.product_id
JOIN categories c ON p.category_id = c.category_id
WHERE o.order_date >= '2026-06-01' AND o.order_date < '2026-07-01'
GROUP BY c.category_name ORDER BY revenue DESC LIMIT 3""",
            "chart": "bar", "x": "category", "y": "revenue",
            "title": "Top categories by June revenue",
        }
    if "region" in normalized:
        return {
            "sql": "SELECT region, ROUND(SUM(revenue), 2) AS revenue FROM orders GROUP BY region ORDER BY revenue DESC",
            "chart": "bar", "x": "region", "y": "revenue",
            "title": "Revenue by region",
        }
    return {
        "sql": "SELECT order_date, ROUND(SUM(revenue), 2) AS revenue FROM orders GROUP BY order_date ORDER BY order_date",
        "chart": "line", "x": "order_date", "y": "revenue", "title": "Revenue over time",
    }


def _extract_json(content: str) -> dict[str, Any]:
    cleaned = re.sub(r"^```(?:json)?|```$", "", content.strip(), flags=re.MULTILINE).strip()
    return json.loads(cleaned)


def create_plan(question: str, schema: str = SCHEMA, uploaded_data: bool = False) -> tuple[dict[str, Any], str]:
    """Return the SQL/chart plan and state whether it came from demo or LLM mode."""
    token = os.getenv("HF_TOKEN")
    model = os.getenv("HF_LLM_MODEL")
    if not token or not model:
        if uploaded_data:
            return {
                "sql": "SELECT * FROM uploaded_data LIMIT 100", "chart": "table",
                "x": "", "y": "", "title": "Uploaded data preview",
            }, "Demo mode (add an HF token for natural-language CSV analysis)"
        return _demo_plan(question), "Demo mode"
    client = InferenceClient(token=token)
    system = (
        "You are a careful data analyst. Return valid JSON only with keys sql, chart, x, y, title. "
        "chart must be bar, line, or table. Produce exactly one SQLite SELECT or WITH query. "
        "Never query a table outside the provided schema. " + schema
    )
    response = client.chat_completion(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": question}],
        max_tokens=300,
        temperature=0,
    )
    return _extract_json(response.choices[0].message.content or ""), "Hugging Face LLM mode"
