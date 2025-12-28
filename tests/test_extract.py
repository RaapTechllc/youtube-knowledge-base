"""Tests for nugget extraction."""

import pytest
from src.extract import chunker, extractor, embeddings
from src.utils import hashing


class TestChunker:
    """Tests for transcript chunking."""

    def test_chunk_transcript(self):
        """Test basic transcript chunking."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")

    def test_chunk_transcript_with_overlap(self):
        """Test that chunks overlap correctly."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")


class TestExtractor:
    """Tests for LLM-based extraction."""

    def test_extract_nuggets(self):
        """Test nugget extraction from video."""
        # TODO: Implement test with mocked Anthropic API
        pytest.skip("Not yet implemented")

    def test_extract_from_niche(self):
        """Test batch extraction for niche."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")


class TestEmbeddings:
    """Tests for embedding generation."""

    def test_generate_embedding(self):
        """Test single embedding generation."""
        # TODO: Implement test with mocked OpenAI API
        pytest.skip("Not yet implemented")

    def test_generate_embeddings_batch(self):
        """Test batch embedding generation."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")


class TestHashing:
    """Tests for deduplication hashing."""

    def test_generate_dedupe_hash(self):
        """Test dedupe hash generation."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")

    def test_dedupe_hash_consistency(self):
        """Test that same inputs produce same hash."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")
