"""Defense-in-depth validation for generated read-only SQL."""

import re
import sqlite3
from pathlib import Path

import pandas as pd
import sqlglot
from sqlglot import exp


ALLOWED_TABLES = {"orders", "products", "categories"}
FORBIDDEN_WORDS = {
    "attach", "alter", "create", "delete", "detach", "drop", "insert", "pragma",
    "replace", "reindex", "update", "vacuum",
}
MAX_ROWS = 500


class UnsafeQueryError(ValueError):
    """Raised when generated SQL violates the app's policy."""


def validate_sql(sql: str, allowed_tables: set[str] | None = None) -> str:
    """Allow one read-only query over known tables and enforce a result limit."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise UnsafeQueryError("The SQL planner returned an empty query.")
    if ";" in cleaned:
        raise UnsafeQueryError("Only one SQL statement is allowed.")
    lowered = cleaned.lower()
    if any(re.search(rf"\b{word}\b", lowered) for word in FORBIDDEN_WORDS):
        raise UnsafeQueryError("Only read-only SELECT queries are allowed.")
    try:
        statement = sqlglot.parse_one(cleaned, read="sqlite")
    except Exception as error:
        raise UnsafeQueryError(f"Invalid SQL: {error}") from error
    if not isinstance(statement, (exp.Select, exp.Union, exp.Subquery, exp.With)):
        raise UnsafeQueryError("The query must begin with SELECT or WITH.")
    tables = {table.name.lower() for table in statement.find_all(exp.Table)}
    permitted = allowed_tables or ALLOWED_TABLES
    if not tables or not tables.issubset(permitted):
        raise UnsafeQueryError("The query may only use approved demo tables.")
    if not re.search(r"\blimit\s+\d+\b", lowered):
        cleaned = f"{cleaned} LIMIT {MAX_ROWS}"
    return cleaned


def _readonly_authorizer(action, arg1, arg2, database_name, source):
    """SQLite's final enforcement layer: deny all writes and schema changes."""
    allowed = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_TRANSACTION,
    }
    return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY


def execute_readonly(database_path: Path, sql: str, allowed_tables: set[str] | None = None) -> pd.DataFrame:
    validated = validate_sql(sql, allowed_tables)
    uri = f"file:{database_path.as_posix()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.set_authorizer(_readonly_authorizer)
    connection.set_progress_handler(lambda: 1, 100_000)
    try:
        return pd.read_sql_query(validated, connection)
    finally:
        connection.close()
