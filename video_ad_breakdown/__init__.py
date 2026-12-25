"""Bulk video ad creative teardown CLI & Python client backed by Suprsonic (/v1/video/ad-breakdown)."""

from .client import AdBreakdownError, BreakdownResult, breakdown_many, breakdown_url, export_csv, export_markdown, export_scenes_csv

__version__ = "0.1.0"
__all__ = [
    "AdBreakdownError",
    "BreakdownResult",
    "breakdown_url",
    "breakdown_many",
    "export_csv",
    "export_scenes_csv",
    "export_markdown",
    "__version__",
]
