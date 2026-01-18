"""
SQL Validation Rules.

Deterministic SQL validation to ensure queries are safe and cost-effective.
"""

import re
from typing import NamedTuple


class SQLValidationError(Exception):
    """Exception raised when SQL validation fails."""

    pass


class ValidationResult(NamedTuple):
    """Result of SQL validation."""

    valid: bool
    sql: str
    error: str | None = None


# Forbidden keywords that could modify data or schema
FORBIDDEN_KEYWORDS = [
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "CREATE",
    "MERGE",
    "TRUNCATE",
    "GRANT",
    "REVOKE",
    "EXECUTE",
    "CALL",
    "EXEC",
]

# Pattern to detect SELECT * (with optional table alias)
SELECT_STAR_PATTERN = re.compile(
    r"\bSELECT\s+(\w+\.)?\*\s*(?:,|\bFROM\b)",
    re.IGNORECASE,
)

# Pattern to detect data_particao filter
DATA_PARTICAO_PATTERN = re.compile(
    r"\bdata_particao\b",
    re.IGNORECASE,
)

# Pattern to detect LIMIT clause
LIMIT_PATTERN = re.compile(
    r"\bLIMIT\s+\d+",
    re.IGNORECASE,
)

# Pattern to detect aggregation functions
AGGREGATION_PATTERN = re.compile(
    r"\b(COUNT|SUM|AVG|MIN|MAX|GROUP\s+BY)\b",
    re.IGNORECASE,
)

# Maximum limit for non-aggregated queries
MAX_LIMIT = 1000


def validate_sql(sql: str, require_partition_filter: bool = True) -> ValidationResult:
    """
    Validate SQL query for safety and cost-effectiveness.

    Rules:
    1. Only SELECT statements allowed
    2. No forbidden keywords (INSERT, UPDATE, DELETE, DROP, etc.)
    3. No SELECT * allowed
    4. data_particao filter required (when require_partition_filter=True)
    5. LIMIT required for non-aggregated queries

    Args:
        sql: The SQL query to validate.
        require_partition_filter: If True, require data_particao filter.

    Returns:
        ValidationResult with valid flag, cleaned SQL, and optional error.

    Raises:
        SQLValidationError: If validation fails.
    """
    if not sql or not sql.strip():
        return ValidationResult(
            valid=False,
            sql="",
            error="SQL query is empty",
        )

    # Clean the SQL
    sql = sql.strip()

    # Remove trailing semicolons
    sql = sql.rstrip(";").strip()

    # Remove code fences if present
    sql = re.sub(r"^```(?:sql)?\s*", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\s*```$", "", sql)
    sql = sql.strip()

    # Check if it starts with SELECT
    if not sql.upper().startswith("SELECT"):
        return ValidationResult(
            valid=False,
            sql=sql,
            error="Only SELECT statements are allowed",
        )

    # Check for forbidden keywords
    sql_upper = sql.upper()
    for keyword in FORBIDDEN_KEYWORDS:
        # Use word boundary to avoid false positives
        pattern = rf"\b{keyword}\b"
        if re.search(pattern, sql_upper):
            return ValidationResult(
                valid=False,
                sql=sql,
                error=f"Forbidden keyword detected: {keyword}",
            )

    # Check for SELECT *
    if SELECT_STAR_PATTERN.search(sql):
        return ValidationResult(
            valid=False,
            sql=sql,
            error="SELECT * is not allowed. Please specify columns explicitly.",
        )

    # Check for data_particao filter
    if require_partition_filter and not DATA_PARTICAO_PATTERN.search(sql):
        return ValidationResult(
            valid=False,
            sql=sql,
            error="Query must filter by data_particao (partition column) to control costs",
        )

    # Check for LIMIT in non-aggregated queries
    has_aggregation = AGGREGATION_PATTERN.search(sql)
    has_limit = LIMIT_PATTERN.search(sql)

    if not has_aggregation and not has_limit:
        # Auto-add LIMIT for safety
        sql = f"{sql}\nLIMIT {MAX_LIMIT}"

    return ValidationResult(
        valid=True,
        sql=sql,
        error=None,
    )
