"""Simple token-based transcript chunking.

Transcripts are clean text, so we use simple chunking without complex document processing.
"""

from typing import List, Dict, Any


def chunk_transcript(
    transcript: str,
    chunk_size: int = 8000,
    overlap: int = 500
) -> List[Dict[str, Any]]:
    """Chunk transcript into overlapping segments.

    Args:
        transcript: Full transcript text
        chunk_size: Target chunk size in characters (~2000 tokens)
        overlap: Overlap between chunks in characters

    Returns:
        List of chunks with metadata:
            - text: Chunk content
            - start_char: Starting character position
            - end_char: Ending character position

    Notes:
        - Uses character-based chunking (approx 4 chars per token)
        - Preserves sentence boundaries where possible
        - Overlaps chunks to maintain context
        - Most videos (<1 hour) will fit in a single chunk
    """
    # Short transcripts don't need chunking
    if len(transcript) <= chunk_size:
        return [{
            'text': transcript,
            'start_char': 0,
            'end_char': len(transcript)
        }]

    chunks = []
    start = 0

    while start < len(transcript):
        end = start + chunk_size

        # If not the last chunk, try to break at a sentence boundary
        if end < len(transcript):
            # Look for period + space within last 200 chars
            search_start = max(start, end - 200)
            last_period = transcript.rfind('. ', search_start, end)
            if last_period != -1:
                end = last_period + 1

        chunk_text = transcript[start:end]

        chunks.append({
            'text': chunk_text,
            'start_char': start,
            'end_char': end
        })

        # Move start forward with overlap
        start = end - overlap

    return chunks
