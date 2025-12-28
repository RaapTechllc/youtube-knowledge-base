"""YouTube transcript fetching using youtube-transcript-api.

Handles auto-generated and manual transcripts without browser automation.
"""

from typing import Dict, Tuple
from enum import Enum
from youtube_transcript_api import YouTubeTranscriptApi


class TranscriptStatus(str, Enum):
    """Transcript status codes."""
    OK = "ok"
    MISSING = "missing"
    DISABLED = "disabled"
    ERROR = "error"
    NON_ENGLISH = "non_english"
    TOO_SHORT = "too_short"
    RATE_LIMITED = "rate_limited"


def get_transcript(video_id: str) -> Tuple[str, TranscriptStatus]:
    """Fetch transcript for a YouTube video.

    Args:
        video_id: YouTube video ID (11 chars)

    Returns:
        Tuple of (transcript_text, status_code)
            - transcript_text: Full transcript as string (empty if failed)
            - status_code: TranscriptStatus enum value

    Notes:
        - Handles auto-generated and manual transcripts
        - Filters for English transcripts only
        - Skips videos under 60 seconds (too_short)
    """
    try:
        # Get list of available transcripts using static method
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        # Try to find English transcript (prefer manual > auto-generated)
        transcript = None
        try:
            # First try manually created transcripts (higher quality)
            transcript = transcript_list.find_manually_created_transcript(['en'])
        except:
            try:
                # Fall back to auto-generated transcripts
                transcript = transcript_list.find_generated_transcript(['en'])
            except:
                # No English transcript available
                return ("", TranscriptStatus.NON_ENGLISH)

        # Fetch transcript segments
        segments = transcript.fetch()

        # Concatenate all text with spaces (segments have .text attribute)
        full_text = " ".join([seg.text for seg in segments])

        # Check minimum length (approx 100 words = 60 seconds of speech)
        word_count = len(full_text.split())
        if word_count < 100:
            return (full_text, TranscriptStatus.TOO_SHORT)

        return (full_text, TranscriptStatus.OK)

    except Exception as e:
        # Check for specific error types in the exception message
        error_msg = str(e).lower()

        # Check for rate limiting / IP blocking (highest priority)
        if any(keyword in error_msg for keyword in ['blocking', 'blocked', 'too many requests', 'rate limit']):
            print(f"RATE LIMIT detected for {video_id}: {e}")
            return ("", TranscriptStatus.RATE_LIMITED)
        elif 'transcript' in error_msg and 'disabled' in error_msg:
            return ("", TranscriptStatus.DISABLED)
        elif 'no transcript' in error_msg or 'could not retrieve' in error_msg:
            return ("", TranscriptStatus.MISSING)
        else:
            # Catch-all for other errors (network issues, malformed responses, etc.)
            print(f"Error fetching transcript for {video_id}: {e}")
            return ("", TranscriptStatus.ERROR)
