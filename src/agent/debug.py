"""
Debug utilities for the agent.

Enable debug mode by setting DEBUG=1 environment variable.
"""

import os


def is_debug() -> bool:
    """Check if debug mode is enabled via DEBUG env var."""
    return os.getenv("DEBUG", "").lower() in ("1", "true", "yes")


def debug_log(title: str, content: str, truncate: int | None = None) -> None:
    """
    Print debug information if DEBUG mode is enabled.

    Args:
        title: Header for the debug section
        content: Content to display
        truncate: Optional max length before truncating (None = no limit)
    """
    if not is_debug():
        return

    print()
    print(f"{'=' * 60}")
    print(f"🐛 DEBUG: {title}")
    print(f"{'=' * 60}")

    if truncate and len(content) > truncate:
        print(content[:truncate])
        print(f"... [truncated, total {len(content)} chars]")
    else:
        print(content)

    print(f"{'=' * 60}")
    print()
