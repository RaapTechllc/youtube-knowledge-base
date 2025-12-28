"""Main nugget extraction logic using LLM.

Calls LLM API (OpenRouter or Anthropic) to extract insights from transcripts.
"""

import json
from typing import Dict, Any, List
from src.extract.prompts import get_extraction_prompt
from src.extract.chunker import chunk_transcript
from src.config import config


def extract_nuggets(
    transcript: str,
    creator: str,
    video_title: str,
    channel_name: str,
    video_id: str
) -> List[Dict[str, Any]]:
    """Extract nuggets from a video transcript using LLM.

    Args:
        transcript: Full video transcript
        creator: Creator name
        video_title: Video title
        channel_name: Channel name
        video_id: Video ID for evidence linking

    Returns:
        List of nugget dicts ready for database insertion

    Raises:
        ValueError: If LLM returns invalid JSON
        Exception: If API call fails
    """
    # Chunk transcript if needed (for long videos)
    chunks = chunk_transcript(transcript)

    all_nuggets = []

    for chunk in chunks:
        # Generate prompt
        prompt = get_extraction_prompt(
            transcript_text=chunk['text'],
            creator=creator,
            video_title=video_title,
            channel_name=channel_name
        )

        # Call LLM API (OpenRouter or direct Anthropic)
        try:
            if config.use_openrouter():
                response_text = _call_openrouter(prompt)
            else:
                response_text = _call_anthropic(prompt)

            # Remove markdown code blocks if present
            if response_text.startswith("```"):
                # Extract JSON from code block
                lines = response_text.split('\n')
                response_text = '\n'.join(lines[1:-1])

            result = json.loads(response_text)
            nuggets = result.get('nuggets', [])

            # Adjust character positions for chunk offset
            for nugget in nuggets:
                if 'evidence_start_char' in nugget and nugget['evidence_start_char'] is not None:
                    nugget['evidence_start_char'] += chunk['start_char']
                if 'evidence_end_char' in nugget and nugget['evidence_end_char'] is not None:
                    nugget['evidence_end_char'] += chunk['start_char']

            all_nuggets.extend(nuggets)

        except json.JSONDecodeError as e:
            print(f"Warning: Failed to parse LLM response: {e}")
            print(f"Response text: {response_text[:200]}...")
            continue
        except Exception as e:
            print(f"Error calling LLM API: {e}")
            raise

    return all_nuggets


def _call_openrouter(prompt: str) -> str:
    """Call OpenRouter API with the extraction prompt.

    Args:
        prompt: Formatted extraction prompt

    Returns:
        Response text from the LLM
    """
    from openai import OpenAI

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=config.OPENROUTER_API_KEY
    )

    response = client.chat.completions.create(
        model=config.LLM_MODEL,
        messages=[{
            "role": "user",
            "content": prompt
        }],
        max_tokens=4096
    )

    return response.choices[0].message.content


def _call_anthropic(prompt: str) -> str:
    """Call Anthropic API directly with the extraction prompt.

    Args:
        prompt: Formatted extraction prompt

    Returns:
        Response text from Claude
    """
    from anthropic import Anthropic

    auth_token = config.get_anthropic_auth()
    client = Anthropic(api_key=auth_token)

    response = client.messages.create(
        model=config.ANTHROPIC_DIRECT_MODEL,
        max_tokens=4096,
        messages=[{
            "role": "user",
            "content": prompt
        }]
    )

    return response.content[0].text


def validate_nugget(nugget: Dict[str, Any]) -> bool:
    """Validate nugget has required fields and valid scores.

    Args:
        nugget: Nugget dict to validate

    Returns:
        True if nugget is valid, False otherwise
    """
    required_fields = ['insight', 'category', 'evidence_text',
                      'actionability_score', 'credibility_score']

    # Check required fields
    for field in required_fields:
        if field not in nugget or not nugget[field]:
            return False

    # Validate scores are integers in range
    try:
        actionability = int(nugget['actionability_score'])
        credibility = int(nugget['credibility_score'])
    except (ValueError, TypeError):
        return False

    if not (1 <= actionability <= 10):
        return False
    if not (1 <= credibility <= 10):
        return False

    # Minimum quality threshold (exclude low-quality nuggets)
    if actionability < 6 or credibility < 6:
        return False

    return True
