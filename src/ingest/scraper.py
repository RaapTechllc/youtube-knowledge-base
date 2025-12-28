"""YouTube channel scraper using scrapetube.

Fetches video metadata from YouTube channels without requiring API keys.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import scrapetube


def get_channel_videos(
    channel_id: str,
    days: Optional[int] = None,
    full: bool = False,
    limit: Optional[int] = None
) -> List[Dict[str, Any]]:
    """Get videos from a YouTube channel.

    Args:
        channel_id: YouTube channel ID (UCxxxxxxx format)
        days: Only get videos from last N days (None for all)
        full: Get full channel history (overrides days)
        limit: Maximum number of videos to fetch

    Returns:
        List of video metadata dicts with keys:
            - video_id: YouTube video ID (11 chars)
            - title: Video title
            - description: Video description
            - published_at: ISO timestamp
            - duration_seconds: Video length in seconds
    """
    # Calculate cutoff date if filtering by days
    cutoff_date = None
    if days and not full:
        cutoff_date = datetime.now() - timedelta(days=days)

    # Fetch videos from channel using scrapetube
    videos_generator = scrapetube.get_channel(channel_id=channel_id, limit=limit)

    results = []
    for video in videos_generator:
        try:
            # Parse published date from relative time text
            published_text = video.get('publishedTimeText', {}).get('simpleText', '')
            published_at = _parse_relative_date(published_text)

            # Filter by date if cutoff specified
            if cutoff_date and published_at and published_at < cutoff_date:
                # Videos are in reverse chronological order, so we can break early
                break

            # Parse video metadata
            video_data = {
                'video_id': video.get('videoId', ''),
                'title': _extract_text(video.get('title', {})),
                'description': _extract_text(video.get('descriptionSnippet', {})),
                'published_at': published_at.isoformat() if published_at else None,
                'duration_seconds': _parse_duration(video.get('lengthText', {}))
            }

            results.append(video_data)

        except Exception as e:
            # Log error but continue processing other videos
            print(f"Warning: Failed to parse video {video.get('videoId', 'unknown')}: {e}")
            continue

    return results


def _extract_text(text_obj: Dict[str, Any]) -> str:
    """Extract text from YouTube's nested text object format."""
    if not text_obj:
        return ''

    # Try 'runs' array format (most common)
    if 'runs' in text_obj and text_obj['runs']:
        return ''.join(run.get('text', '') for run in text_obj['runs'])

    # Try 'simpleText' format
    if 'simpleText' in text_obj:
        return text_obj['simpleText']

    return ''


def _parse_duration(length_obj: Dict[str, Any]) -> Optional[int]:
    """Parse duration from YouTube's length format (MM:SS or HH:MM:SS) to seconds."""
    if not length_obj:
        return None

    duration_text = length_obj.get('simpleText', '')
    if not duration_text:
        return None

    try:
        parts = duration_text.split(':')
        if len(parts) == 2:  # MM:SS
            minutes, seconds = map(int, parts)
            return minutes * 60 + seconds
        elif len(parts) == 3:  # HH:MM:SS
            hours, minutes, seconds = map(int, parts)
            return hours * 3600 + minutes * 60 + seconds
    except (ValueError, AttributeError):
        return None

    return None


def _parse_relative_date(relative_text: str) -> Optional[datetime]:
    """Parse relative date like '2 days ago' or '1 week ago' to datetime."""
    if not relative_text:
        return None

    relative_text = relative_text.lower().strip()
    now = datetime.now()

    try:
        # Handle "X time_unit ago" format
        if 'ago' in relative_text:
            parts = relative_text.replace('ago', '').strip().split()
            if len(parts) >= 2:
                value = int(parts[0])
                unit = parts[1]

                if 'second' in unit:
                    return now - timedelta(seconds=value)
                elif 'minute' in unit:
                    return now - timedelta(minutes=value)
                elif 'hour' in unit:
                    return now - timedelta(hours=value)
                elif 'day' in unit:
                    return now - timedelta(days=value)
                elif 'week' in unit:
                    return now - timedelta(weeks=value)
                elif 'month' in unit:
                    return now - timedelta(days=value * 30)  # Approximate
                elif 'year' in unit:
                    return now - timedelta(days=value * 365)  # Approximate

        # Handle "Streamed X time_unit ago" format
        if 'streamed' in relative_text:
            return _parse_relative_date(relative_text.replace('streamed', '').strip())

    except (ValueError, IndexError):
        pass

    # If parsing fails, return None (video will be included if no date filter)
    return None
