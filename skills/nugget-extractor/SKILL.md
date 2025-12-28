---
name: nugget-extractor
description: Extract high-value insights (nuggets) from YouTube transcripts using LLM analysis. Use when Claude needs to: process new transcripts, extract actionable insights, or populate the knowledge base.
---

# Nugget Extractor

## Overview

LLM-powered extraction of actionable insights from raw transcripts. Outputs structured JSON with evidence spans.

## Commands

### Extract from unprocessed videos
```bash
python -m src.cli extract --niche ai
```

### Extract from specific video
```bash
python -m src.cli extract --video-id <uuid>
```

### Dry run (preview without saving)
```bash
python -m src.cli extract --niche ai --dry-run
```

## Extraction Rules

### What makes a valid nugget:

1. **Traceable**: Must link to specific transcript span (evidence_text)
2. **Actionable**: Score 7+ means "I can do this tomorrow"
3. **Credible**: First-hand experience scores higher than theory
4. **Specific**: Names, numbers, tools — not generic advice
5. **Friend test**: Would you text this to a friend?

### First-hand detection signals:
- "I", "we", "our team", "when I tried", "last week I"
- Specific results: "increased CTR by 23%"
- Tool names + personal experience

### Skip these:
- Generic advice ("work hard", "be consistent")
- Clickbait without substance
- Repeated points (dedupe via hash)

## Output Schema

```json
{
  "nuggets": [
    {
      "insight": "Use 3-point lighting with key light above eye level for thumbnail shoots",
      "category": "production",
      "evidence_text": "I switched to this 3-point setup last month and our thumbnail CTR went from 4.2 to 6.1 percent",
      "evidence_start_char": 12453,
      "evidence_end_char": 12571,
      "source_timestamp": "14:23",
      "applies_to": "thumbnail",
      "metric": "CTR",
      "change_type": "tweak",
      "expected_impact": "increase thumbnail click-through rate",
      "actionability_score": 9,
      "credibility_score": 8,
      "is_first_hand": true
    }
  ],
  "claims": [
    {
      "statement": "3-point lighting with elevated key light improves thumbnail CTR",
      "claim_type": "causal",
      "supporting_nugget_index": 0
    }
  ]
}
```

## Validation Rules

- If `claim_type = 'causal'` AND `credibility_score < 7` → flag for review
- Dedupe hash = hash(normalized_insight + creator + video_id + evidence_span)
- Skip if duplicate hash exists
