"""Tests for ingestion pipeline."""

import pytest
from src.ingest import scraper, transcripts, pipeline


class TestScraper:
    """Tests for YouTube channel scraper."""

    def test_get_channel_videos(self):
        """Test fetching videos from a channel."""
        # TODO: Implement test with mocked scrapetube
        pytest.skip("Not yet implemented")

    def test_get_channel_videos_with_date_filter(self):
        """Test filtering videos by date range."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")


class TestTranscripts:
    """Tests for transcript fetching."""

    def test_get_transcript_success(self):
        """Test successful transcript fetch."""
        # TODO: Implement test with mocked youtube_transcript_api
        pytest.skip("Not yet implemented")

    def test_get_transcript_missing(self):
        """Test handling of missing transcripts."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")

    def test_get_transcript_non_english(self):
        """Test filtering non-English transcripts."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")


class TestPipeline:
    """Tests for ingestion pipeline orchestration."""

    def test_ingest_channel(self):
        """Test channel ingestion pipeline."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")

    def test_ingest_niche(self):
        """Test niche ingestion."""
        # TODO: Implement test
        pytest.skip("Not yet implemented")
