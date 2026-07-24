"""Creates a small local retail dataset for the analyst demo."""

import sqlite3
from pathlib import Path

import pandas as pd


DATABASE_PATH = Path(__file__).parent / "data" / "sales.db"


def create_demo_database() -> Path:
    """Create deterministic sample data once, then return its path."""
    DATABASE_PATH.parent.mkdir(exist_ok=True)
    if DATABASE_PATH.exists():
        return DATABASE_PATH

    connection = sqlite3.connect(DATABASE_PATH)
    connection.executescript(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY,
            category_name TEXT NOT NULL
        );
        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL,
            category_id INTEGER NOT NULL REFERENCES categories(category_id),
            unit_price REAL NOT NULL
        );
        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY,
            order_date TEXT NOT NULL,
            product_id INTEGER NOT NULL REFERENCES products(product_id),
            quantity INTEGER NOT NULL,
            revenue REAL NOT NULL,
            region TEXT NOT NULL
        );

        INSERT INTO categories VALUES
            (1, 'Electronics'), (2, 'Home & Kitchen'), (3, 'Fitness');
        INSERT INTO products VALUES
            (1, 'Wireless Headphones', 1, 89.99),
            (2, 'Smart Speaker', 1, 59.99),
            (3, 'Coffee Maker', 2, 74.99),
            (4, 'Yoga Mat', 3, 24.99),
            (5, 'Resistance Bands', 3, 19.99);
        INSERT INTO orders VALUES
            (1, '2026-05-03', 1, 12, 1079.88, 'North'),
            (2, '2026-05-10', 3, 9, 674.91, 'South'),
            (3, '2026-05-18', 4, 18, 449.82, 'East'),
            (4, '2026-05-21', 2, 15, 899.85, 'West'),
            (5, '2026-06-02', 1, 21, 1889.79, 'North'),
            (6, '2026-06-07', 5, 25, 499.75, 'South'),
            (7, '2026-06-12', 3, 17, 1274.83, 'East'),
            (8, '2026-06-19', 2, 19, 1139.81, 'West'),
            (9, '2026-06-23', 4, 31, 774.69, 'North'),
            (10, '2026-07-02', 1, 24, 2159.76, 'South'),
            (11, '2026-07-09', 3, 14, 1049.86, 'East'),
            (12, '2026-07-15', 5, 32, 639.68, 'West');
        """
    )
    connection.commit()
    connection.close()
    return DATABASE_PATH


def import_uploaded_csv(uploaded_file) -> Path:
    """Replace the optional user-data table with a CSV uploaded through Streamlit."""
    database_path = create_demo_database()
    dataframe = pd.read_csv(uploaded_file)
    if dataframe.empty:
        raise ValueError("The uploaded CSV has no rows.")
    if len(dataframe.columns) > 40:
        raise ValueError("Use a CSV with at most 40 columns for this demo.")
    connection = sqlite3.connect(database_path)
    try:
        dataframe.to_sql("uploaded_data", connection, if_exists="replace", index=False)
    finally:
        connection.close()
    return database_path


def database_schema(database_path: Path, include_uploaded_data: bool) -> str:
    """Return a schema description that can safely be shared with the SQL planner."""
    table_names = ["orders", "products", "categories"]
    if include_uploaded_data:
        table_names.append("uploaded_data")
    connection = sqlite3.connect(database_path)
    try:
        descriptions = []
        for table in table_names:
            columns = connection.execute(f'PRAGMA table_info("{table}")').fetchall()
            descriptions.append(f"{table}(" + ", ".join(f"{name} {kind}" for _, name, kind, *_ in columns) + ")")
        return "\n".join(descriptions)
    finally:
        connection.close()
