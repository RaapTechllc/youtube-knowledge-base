---
name: digest-generator
description: Generate weekly newsletter digests from extracted nuggets in Morning Brew style. Use when Claude needs to: compile weekly insights, create shareable summaries, or prepare newsletter content.
---

# Digest Generator

## Overview

Compiles weekly nuggets into a clean, scannable newsletter format inspired by Morning Brew.

## Commands

### Generate current week's digest
```bash
python -m src.cli digest --niche ai
```

### Generate specific week
```bash
python -m src.cli digest --niche ai --week 2024-12-23
```

### Preview without saving
```bash
python -m src.cli digest --niche ai --preview
```

## Newsletter Structure

```markdown
# 🧠 AI Creator Insights | Week of Dec 23, 2024

## 🔥 Top 3 This Week

### 1. [Insight headline]
**Creator** shared that [insight summary].

> "[Evidence quote]"

**Try this:** [Actionable takeaway]

---

## 💡 Quick Hits

- **Workflow**: [Creator] now uses [tool] for [task]
- **Tool**: [New tool] launched with [key feature]
- **Strategy**: [Creator] recommends [approach] for [outcome]

---

## 📊 By Category

### Production
- [Nugget 1]
- [Nugget 2]

### Tools
- [Nugget 1]

---

## 🔗 Source Videos

| Creator | Video | Published |
|---------|-------|-----------|
| Cole Medin | [Title](url) | Dec 24 |
| Hormozi | [Title](url) | Dec 22 |

---

*Reply with what you'd like more of. See you next week.*
```

## Formatting Rules

1. **Top 3**: Highest combined (actionability + credibility) scores
2. **Quick Hits**: One-liner format, scannable
3. **By Category**: Group remaining nuggets
4. **Source Videos**: Link back for deep dives
5. **Mobile-friendly**: Short paragraphs, clear headers

## Output

- Saves to `digests` table (markdown content)
- Optionally triggers email via Resend/SendGrid (Phase 5)
