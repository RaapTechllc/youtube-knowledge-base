"""YouTube video ingestion and transcript extraction."""

from .pipeline import ingest_channel, ingest_niche

__all__ = ["ingest_channel", "ingest_niche"]
