"""Niche-specific extraction prompts.

Each niche has customized prompts to extract relevant insights
specific to that domain.
"""

from typing import Dict, Any


# Niche configurations
NICHE_CONFIGS: Dict[str, Dict[str, Any]] = {
    "ai": {
        "name": "Artificial Intelligence",
        "categories": ["tool", "technique", "trend", "research", "ethics", "business"],
        "focus_areas": [
            "AI tools and platforms",
            "Machine learning techniques",
            "LLM applications",
            "AI safety and ethics",
            "Automation opportunities",
            "AI business models"
        ],
        "prompt_suffix": """
Focus especially on:
- Specific AI tools, models, or platforms mentioned
- Practical implementation techniques
- Emerging trends in AI/ML
- Ethical considerations and safety
- Real-world applications and use cases
"""
    },
    "business": {
        "name": "Business & Entrepreneurship",
        "categories": ["strategy", "marketing", "finance", "growth", "operations", "leadership"],
        "focus_areas": [
            "Business strategies and frameworks",
            "Marketing and growth tactics",
            "Financial management",
            "Operational efficiency",
            "Leadership and management",
            "Market trends"
        ],
        "prompt_suffix": """
Focus especially on:
- Actionable business strategies
- Marketing tactics and growth hacks
- Financial metrics and KPIs
- Operational frameworks
- Leadership principles
- Market opportunities and trends
"""
    },
    "tech": {
        "name": "Technology & Software",
        "categories": ["framework", "architecture", "tooling", "best-practice", "security", "performance"],
        "focus_areas": [
            "Software frameworks and libraries",
            "System architecture patterns",
            "Developer tools and workflows",
            "Best practices and conventions",
            "Security considerations",
            "Performance optimization"
        ],
        "prompt_suffix": """
Focus especially on:
- Specific frameworks, libraries, or tools
- Architectural patterns and design decisions
- Development best practices
- Security vulnerabilities and mitigations
- Performance optimization techniques
- Code quality and maintainability
"""
    },
    "finance": {
        "name": "Finance & Investing",
        "categories": ["investing", "trading", "analysis", "strategy", "risk", "markets"],
        "focus_areas": [
            "Investment strategies",
            "Trading techniques",
            "Market analysis",
            "Risk management",
            "Financial instruments",
            "Economic trends"
        ],
        "prompt_suffix": """
Focus especially on:
- Specific investment strategies and frameworks
- Trading signals and indicators
- Market analysis techniques
- Risk management approaches
- Financial products and instruments
- Economic trends and their implications
"""
    },
    "health": {
        "name": "Health & Wellness",
        "categories": ["nutrition", "exercise", "mental-health", "longevity", "prevention", "treatment"],
        "focus_areas": [
            "Nutrition and diet",
            "Exercise and fitness",
            "Mental health practices",
            "Longevity strategies",
            "Disease prevention",
            "Treatment approaches"
        ],
        "prompt_suffix": """
Focus especially on:
- Evidence-based health recommendations
- Specific nutrition protocols
- Exercise routines and techniques
- Mental health practices
- Preventive measures
- Scientific research and findings
"""
    },
    "marketing": {
        "name": "Marketing & Growth",
        "categories": ["content", "social", "seo", "paid", "email", "conversion"],
        "focus_areas": [
            "Content marketing",
            "Social media strategies",
            "SEO techniques",
            "Paid advertising",
            "Email marketing",
            "Conversion optimization"
        ],
        "prompt_suffix": """
Focus especially on:
- Specific marketing tactics and campaigns
- Channel-specific strategies (social, email, SEO)
- Growth hacking techniques
- Conversion optimization methods
- Audience targeting and segmentation
- Marketing metrics and attribution
"""
    }
}


def get_niche_prompt(niche: str) -> str:
    """Get customized extraction prompt for a specific niche.

    Args:
        niche: Niche identifier (e.g., 'ai', 'business')

    Returns:
        Customized prompt string for that niche
    """
    config = NICHE_CONFIGS.get(niche)

    if not config:
        # Return generic prompt for unknown niches
        return """
Extract actionable insights from this transcript. Focus on:
- Specific tools, techniques, or strategies mentioned
- Data-backed claims and statistics
- Unique perspectives or contrarian views
- Practical advice that viewers can implement
"""

    # Build niche-specific prompt
    categories_str = ", ".join(config['categories'])
    focus_str = "\n".join(f"- {area}" for area in config['focus_areas'])

    prompt = f"""
Extract actionable insights from this {config['name']} transcript.

CATEGORIES TO USE: {categories_str}

FOCUS AREAS:
{focus_str}

{config['prompt_suffix']}

Be specific and extract concrete, actionable information that is valuable
to someone learning about {config['name']}.
"""

    return prompt


def get_niche_categories(niche: str) -> list[str]:
    """Get valid categories for a niche.

    Args:
        niche: Niche identifier

    Returns:
        List of valid category names for the niche
    """
    config = NICHE_CONFIGS.get(niche)
    if not config:
        return ["general", "tool", "strategy", "insight"]

    return config['categories']


def get_niche_info(niche: str) -> Dict[str, Any]:
    """Get full configuration info for a niche.

    Args:
        niche: Niche identifier

    Returns:
        Niche configuration dictionary
    """
    return NICHE_CONFIGS.get(niche, {
        "name": niche.title(),
        "categories": ["general"],
        "focus_areas": [],
        "prompt_suffix": ""
    })
