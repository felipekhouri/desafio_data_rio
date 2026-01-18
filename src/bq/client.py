"""
BigQuery Client Wrapper.

Provides a safe, cost-aware interface to BigQuery.
"""

import os
from typing import Any

from google.cloud import bigquery
from google.cloud.exceptions import GoogleCloudError


class BigQueryClient:
    """Safe BigQuery client with cost controls."""

    # Default maximum bytes billed (1 GB)
    DEFAULT_MAX_BYTES = 1_000_000_000

    def __init__(
        self,
        project: str | None = None,
        max_bytes_billed: int | None = None,
    ) -> None:
        """
        Initialize the BigQuery client.

        Args:
            project: GCP project ID. If None, uses default from environment.
            max_bytes_billed: Maximum bytes to process. If None, reads from
                              MAX_BYTES_BILLED env var or uses default.
        """
        self.project = project or os.getenv("GOOGLE_CLOUD_PROJECT")
        self.max_bytes_billed = max_bytes_billed or int(
            os.getenv("MAX_BYTES_BILLED", self.DEFAULT_MAX_BYTES)
        )
        self._client: bigquery.Client | None = None

    @property
    def client(self) -> bigquery.Client:
        """Lazy-load BigQuery client."""
        if self._client is None:
            self._client = bigquery.Client(project=self.project)
        return self._client

    def dry_run(self, sql: str) -> dict[str, Any]:
        """
        Perform a dry run to estimate query cost.

        Args:
            sql: The SQL query to estimate.

        Returns:
            Dict with 'bytes_processed', 'bytes_billed', and 'cache_hit'.
        """
        job_config = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)

        try:
            job = self.client.query(sql, job_config=job_config)
            return {
                "bytes_processed": job.total_bytes_processed,
                "bytes_billed": job.total_bytes_billed or 0,
                "cache_hit": False,
            }
        except GoogleCloudError as e:
            raise RuntimeError(f"Dry run failed: {e}") from e

    def execute(
        self,
        sql: str,
        check_cost: bool = True,
    ) -> tuple[list[dict], dict[str, Any]]:
        """
        Execute a SQL query with cost controls.

        Args:
            sql: The SQL query to execute.
            check_cost: If True, perform dry run first and reject expensive queries.

        Returns:
            Tuple of (results as list of dicts, execution metadata).

        Raises:
            RuntimeError: If query exceeds cost limit or execution fails.
        """
        metadata: dict[str, Any] = {}

        # Optional: dry run to check cost
        if check_cost:
            dry_run_result = self.dry_run(sql)
            metadata["dry_run"] = dry_run_result

            if dry_run_result["bytes_processed"] > self.max_bytes_billed:
                raise RuntimeError(
                    f"Query would process {dry_run_result['bytes_processed']:,} bytes, "
                    f"exceeding limit of {self.max_bytes_billed:,} bytes. "
                    "Please add more restrictive filters."
                )

        # Execute query with cost limit
        job_config = bigquery.QueryJobConfig(
            maximum_bytes_billed=self.max_bytes_billed,
        )

        try:
            job = self.client.query(sql, job_config=job_config)
            result = job.result()

            # Convert to list of dicts
            rows = [dict(row.items()) for row in result]

            metadata["total_bytes_processed"] = job.total_bytes_processed
            metadata["total_bytes_billed"] = job.total_bytes_billed
            metadata["cache_hit"] = job.cache_hit
            metadata["row_count"] = len(rows)

            return rows, metadata

        except GoogleCloudError as e:
            raise RuntimeError(f"Query execution failed: {e}") from e


# Singleton client instance
_client: BigQueryClient | None = None


def get_bq_client() -> BigQueryClient:
    """Get the BigQuery client singleton."""
    global _client
    if _client is None:
        _client = BigQueryClient()
    return _client
