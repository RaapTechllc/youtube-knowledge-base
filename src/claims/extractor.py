"""Extract trackable claims from nuggets using Claude."""

from typing import List, Dict, Any
from src.config import config
from openai import OpenAI
import json
import logging

logger = logging.getLogger(__name__)

CLAIM_EXTRACTION_PROMPT = """Extract specific, falsifiable claims from this insight.

Insight: {insight}
Evidence: {evidence}
Creator: {creator}

Extract claims that are:
1. **Specific**: Contains measurable details (numbers, names, tools)
2. **Falsifiable**: Could be proven true or false
3. **Attributable**: Clear who is making the claim

Types of claims to extract:
- **Descriptive**: "Creator X uses tool Y" or "Method Z takes N hours"
- **Causal**: "Changing X increases Y by N%" or "Using Z improves conversion"

Skip:
- Vague statements ("be consistent", "work hard")
- Opinions without specifics
- General advice

Output JSON only:
{{
  "claims": [
    {{
      "statement": "Clear, normalized claim statement",
      "claim_type": "descriptive" or "causal",
      "category": "tool|metric|process|strategy",
      "confidence": 7
    }}
  ]
}}
"""


def extract_claims_from_nugget(
    nugget: Dict[str, Any],
    use_openrouter: bool = True
) -> List[Dict[str, Any]]:
    """Extract trackable claims from a nugget.

    Args:
        nugget: Nugget dict with insight, evidence, creator
        use_openrouter: Whether to use OpenRouter (default) or direct Anthropic

    Returns:
        List of claim dicts

    Example:
        nugget = {
            'insight': 'MrBeast thumbnails use 3-point lighting',
            'evidence_text': 'In his setup video, he shows...',
            'creator': 'Paddy Galloway'
        }
        claims = extract_claims_from_nugget(nugget)
        # Returns: [
        #   {
        #     'statement': 'MrBeast uses 3-point lighting in thumbnails',
        #     'claim_type': 'descriptive',
        #     'category': 'tool',
        #     'confidence': 8
        #   }
        # ]
    """
    prompt = CLAIM_EXTRACTION_PROMPT.format(
        insight=nugget.get('insight', ''),
        evidence=nugget.get('evidence_text', '')[:500],  # Limit evidence length
        creator=nugget.get('creator', 'Unknown')
    )

    try:
        # Determine which client to use based on API key availability
        use_openrouter_client = use_openrouter and bool(config.OPENROUTER_API_KEY)

        if use_openrouter_client:
            client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=config.OPENROUTER_API_KEY
            )
            model = config.LLM_MODEL
        else:
            if not config.ANTHROPIC_API_KEY:
                raise ValueError("No LLM API key configured")
            from anthropic import Anthropic
            client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
            model = config.ANTHROPIC_DIRECT_MODEL

        # Call LLM
        if use_openrouter_client:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000
            )
            result_text = response.choices[0].message.content
        else:
            response = client.messages.create(
                model=model,
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            result_text = response.content[0].text

        # Parse JSON
        result = json.loads(result_text)
        claims = result.get('claims', [])

        logger.info(f"[Claims] Extracted {len(claims)} claims from nugget")
        return claims

    except json.JSONDecodeError as e:
        logger.error(f"[Claims] Failed to parse JSON: {e}")
        return []
    except Exception as e:
        logger.error(f"[Claims] Extraction failed: {e}")
        return []


def batch_extract_claims(nuggets: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Extract claims from multiple nuggets.

    Args:
        nuggets: List of nugget dicts

    Returns:
        Dict mapping nugget_id to list of claims
    """
    results = {}

    for nugget in nuggets:
        nugget_id = nugget.get('id')
        if not nugget_id:
            continue

        claims = extract_claims_from_nugget(nugget)
        if claims:
            results[nugget_id] = claims

    logger.info(f"[Claims] Batch extracted claims from {len(results)}/{len(nuggets)} nuggets")
    return results
