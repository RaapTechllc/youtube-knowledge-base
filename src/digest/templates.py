"""Morning Brew-style newsletter templates.

Formats nuggets into clean, scannable markdown newsletters.
"""

from typing import List, Dict, Any
from datetime import date


def format_top_nuggets(nuggets: List[Dict[str, Any]]) -> str:
    """Format top 3 nuggets with full details.

    Args:
        nuggets: Top 3 nuggets (sorted by combined scores)

    Returns:
        Markdown formatted section
    """
    lines = []

    for i, nugget in enumerate(nuggets[:3], 1):
        # Headline
        insight = nugget.get('insight', '')
        headline = insight[:80] + '...' if len(insight) > 80 else insight

        lines.extend([
            f"### {i}. {headline}",
            f"**{nugget.get('creator', 'Unknown')}** shared that {nugget.get('insight', '')}",
            "",
        ])

        # Evidence quote
        evidence = nugget.get('evidence_text', '')
        if evidence:
            evidence_snippet = evidence[:200] + '...' if len(evidence) > 200 else evidence
            lines.extend([
                f"> \"{evidence_snippet}\"",
                "",
            ])

        # Actionable takeaway
        expected_impact = nugget.get('expected_impact')
        if expected_impact:
            lines.extend([
                f"**Try this:** {expected_impact}",
                "",
            ])

        lines.extend(["---", ""])

    return "\n".join(lines)


def format_quick_hits(nuggets: List[Dict[str, Any]]) -> str:
    """Format quick hits as scannable one-liners.

    Args:
        nuggets: List of nuggets for quick hits

    Returns:
        Markdown formatted bullet list
    """
    lines = []

    for nugget in nuggets[:7]:  # Max 7 quick hits
        category = nugget.get('category', 'general').title()
        creator = nugget.get('creator', 'Unknown')
        insight = nugget.get('insight', '')

        # Truncate long insights
        if len(insight) > 120:
            insight = insight[:117] + '...'

        lines.append(f"- **{category}**: {creator} - {insight}")

    return "\n".join(lines)


def format_by_category(nuggets: List[Dict[str, Any]]) -> str:
    """Group remaining nuggets by category.

    Args:
        nuggets: List of nuggets to group

    Returns:
        Markdown formatted sections by category
    """
    # Group nuggets by category
    by_category = {}
    for nugget in nuggets:
        category = nugget.get('category', 'general')
        if category not in by_category:
            by_category[category] = []
        by_category[category].append(nugget)

    lines = []

    # Format each category
    for category, category_nuggets in sorted(by_category.items()):
        if not category_nuggets:
            continue

        lines.extend([
            f"### {category.title()}",
            ""
        ])

        # List top 3-5 nuggets per category
        for nugget in category_nuggets[:5]:
            insight = nugget.get('insight', '')
            if len(insight) > 120:
                insight = insight[:117] + '...'

            lines.append(f"- {insight}")

        lines.append("")

    return "\n".join(lines)


def format_source_videos(video_refs: List[Dict[str, Any]]) -> str:
    """Format source videos table.

    Args:
        video_refs: List of video metadata dicts

    Returns:
        Markdown table of source videos
    """
    lines = [
        "| Creator | Video | Published |",
        "|---------|-------|-----------|"
    ]

    for video in video_refs:
        creator = video.get('creator', 'Unknown')
        title = video.get('title', 'Untitled')
        url = video.get('url', '#')
        published = video.get('published', 'N/A')

        # Truncate long titles
        if len(title) > 50:
            title = title[:47] + '...'

        # Format published date (take just YYYY-MM-DD)
        if isinstance(published, str) and len(published) >= 10:
            published = published[:10]

        lines.append(f"| {creator} | [{title}]({url}) | {published} |")

    return "\n".join(lines)


def create_digest_markdown(
    niche: str,
    week_of: date,
    top_nuggets: List[Dict[str, Any]],
    quick_hits: List[Dict[str, Any]],
    categorized: List[Dict[str, Any]],
    source_videos: List[Dict[str, Any]]
) -> str:
    """Create complete digest in Morning Brew style.

    Args:
        niche: Niche name ('AI', 'Business', etc.)
        week_of: Week start date
        top_nuggets: Top 3 nuggets
        quick_hits: Quick hit nuggets
        categorized: Remaining nuggets
        source_videos: Source video metadata

    Returns:
        Complete markdown newsletter
    """
    lines = [
        f"# {niche.title()} Creator Insights | Week of {week_of}",
        "",
        "## Top 3 This Week",
        ""
    ]

    # Top 3 nuggets
    if top_nuggets:
        lines.append(format_top_nuggets(top_nuggets))
    else:
        lines.extend(["*No top nuggets this week*", ""])

    # Quick Hits
    lines.extend([
        "",
        "## Quick Hits",
        ""
    ])

    if quick_hits:
        lines.append(format_quick_hits(quick_hits))
    else:
        lines.append("*No quick hits this week*")

    lines.extend(["", "---", ""])

    # By Category
    if categorized:
        lines.extend([
            "## By Category",
            "",
            format_by_category(categorized)
        ])

    # Source Videos
    lines.extend([
        "---",
        "",
        "## Source Videos",
        ""
    ])

    if source_videos:
        lines.append(format_source_videos(source_videos))
    else:
        lines.append("*No source videos*")

    # Footer
    lines.extend([
        "",
        "---",
        "",
        "*Reply with what you'd like more of. See you next week.*"
    ])

    return "\n".join(lines)
