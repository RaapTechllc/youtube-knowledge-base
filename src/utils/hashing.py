"""Deduplication hash generation for nuggets.

Creates deterministic hashes to prevent duplicate insights.
"""

import hashlib


def normalize_text(text: str) -> str:
    """Normalize text for deduplication.

    Args:
        text: Text to normalize

    Returns:
        Normalized text (lowercase, stripped whitespace, etc.)
    """
    # TODO: Implement text normalization
    # - Convert to lowercase
    # - Strip extra whitespace
    # - Remove punctuation variations
    # - Return normalized string
    raise NotImplementedError("normalize_text not yet implemented")


def generate_dedupe_hash(
    insight: str,
    creator: str,
    video_id: str,
    evidence_span: str
) -> str:
    """Generate dedupe hash for a nugget.

    Args:
        insight: The insight text
        creator: Creator name
        video_id: YouTube video ID
        evidence_span: Evidence text span

    Returns:
        SHA256 hash string

    Formula:
        hash(normalized_insight + creator + video_id + evidence_span)
    """
    # TODO: Implement dedupe hash
    # - Normalize insight text
    # - Concatenate: normalized_insight + creator + video_id + evidence_span
    # - Generate SHA256 hash
    # - Return hex digest
    raise NotImplementedError("generate_dedupe_hash not yet implemented")
