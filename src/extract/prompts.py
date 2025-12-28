"""LLM prompts for nugget extraction.

Contains the extraction prompt from the YouTube Knowledge Base spec.
"""

from typing import Dict, Any


# Main extraction prompt for Claude Opus 4.5
NUGGET_EXTRACTION_PROMPT = """You are an expert insight extractor. Your job is to find high-value, actionable nuggets from YouTube transcripts.

## Input
- Transcript text from a YouTube video
- Creator name: {creator}
- Video title: {video_title}
- Channel: {channel_name}

## Your Task
Extract discrete insights ("nuggets") that meet these criteria:

### Inclusion Criteria
1. **Specific**: Contains names, numbers, tools, or concrete techniques
2. **Actionable**: Reader could implement this tomorrow (score 7+ on actionability)
3. **Credible**: Based on direct experience OR specific analysis of someone's method
4. **Novel**: Not generic advice like "be consistent" or "work hard"

### First-Hand Signals (higher credibility)
- Pronouns: "I", "we", "our team", "when I tried"
- Results: "increased by X%", "saved Y hours"
- Specifics: tool names + personal workflow

### Second-Hand Signals (medium credibility)
- "Hormozi does X because..."
- "If you look at MrBeast's thumbnails, you'll notice..."
- Analysis with specific evidence

### Skip These
- Generic advice without specifics
- Clickbait statements without substance
- Promotional content for their own products
- Repeated points from earlier in transcript

## Transcript
{transcript_text}

## Output Format
Return JSON only. No markdown, no explanation.

{{
  "nuggets": [
    {{
      "insight": "Clear, actionable statement of the insight",
      "category": "workflow|production|funnel|tool|strategy",
      "evidence_text": "Exact quote from transcript proving this insight",
      "evidence_start_char": 12345,
      "evidence_end_char": 12456,
      "source_timestamp": "12:34",
      "applies_to": "thumbnail|offer|landing_page|script|email|ad|pricing|hiring|workflow|studio|null",
      "metric": "CTR|CVR|AOV|CAC|RPM|retention|time_saved|revenue|engagement|null",
      "change_type": "test|tweak|overhaul|discovery|null",
      "expected_impact": "What outcome this should produce",
      "actionability_score": 8,
      "credibility_score": 7,
      "is_first_hand": true
    }}
  ]
}}

## Scoring Guide

### Actionability (1-10)
- 10: Step-by-step instructions I can follow right now
- 7-9: Clear technique, might need minor research
- 4-6: General direction, needs significant adaptation
- 1-3: Conceptual only, not implementable

### Credibility (1-10)
- 10: First-hand with specific metrics
- 7-9: First-hand experience OR detailed analysis with evidence
- 4-6: Second-hand but specific
- 1-3: Theory or hearsay

Extract 5-15 nuggets per video. Focus on quality over quantity.
"""


def get_extraction_prompt(
    transcript_text: str,
    creator: str,
    video_title: str,
    channel_name: str
) -> str:
    """Generate extraction prompt for Claude.

    Args:
        transcript_text: Full or chunked transcript text
        creator: Creator/channel name
        video_title: Video title
        channel_name: Channel name

    Returns:
        Formatted prompt string ready for Claude API
    """
    return NUGGET_EXTRACTION_PROMPT.format(
        transcript_text=transcript_text,
        creator=creator,
        video_title=video_title,
        channel_name=channel_name
    )
