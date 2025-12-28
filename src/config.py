"""Configuration management for YouTube Knowledge Base.

Loads environment variables and provides singleton access to services.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class Config:
    """Configuration class for YouTube Knowledge Base."""

    # Supabase
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")

    # OpenAI (for embeddings)
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # LLM Provider (for extraction)
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "google/gemini-3-flash-preview")
    # Cost-effective alternatives: "x-ai/grok-2-1212" ($2/$10), "anthropic/claude-3.5-sonnet" ($3/$15)
    # Expensive (not recommended): "anthropic/claude-opus-4-5" ($3/$15 per 1M tokens)
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "google/gemini-embedding-001")

    # Anthropic (fallback if not using OpenRouter)
    ANTHROPIC_AUTH_TOKEN: str = os.getenv("ANTHROPIC_AUTH_TOKEN", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_DIRECT_MODEL: str = os.getenv("ANTHROPIC_DIRECT_MODEL", "claude-3-5-sonnet-20241022")

    # Optional: Email delivery (Phase 7.4)
    RESEND_API_KEY: str = os.getenv("RESEND_API_KEY", "")
    SENDGRID_API_KEY: str = os.getenv("SENDGRID_API_KEY", "")

    # API Server (Phase 7.3)
    API_KEY: str = os.getenv("API_KEY", "")
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    API_RATE_LIMIT: int = int(os.getenv("API_RATE_LIMIT", "60"))  # requests per minute

    @classmethod
    def validate(cls) -> None:
        """Validate that required environment variables are set."""
        required = {
            "SUPABASE_URL": cls.SUPABASE_URL,
            "SUPABASE_KEY": cls.SUPABASE_KEY,
            "OPENAI_API_KEY": cls.OPENAI_API_KEY,
        }

        missing = [key for key, value in required.items() if not value]

        # Check that we have either OpenRouter or Anthropic credentials
        has_openrouter = bool(cls.OPENROUTER_API_KEY)
        has_anthropic = bool(cls.ANTHROPIC_AUTH_TOKEN or cls.ANTHROPIC_API_KEY)

        if not has_openrouter and not has_anthropic:
            missing.append("OPENROUTER_API_KEY or (ANTHROPIC_AUTH_TOKEN/ANTHROPIC_API_KEY)")

        if missing:
            raise ValueError(
                f"Missing required environment variables: {', '.join(missing)}\\n"
                f"Please set them in your .env file. See .env.example for reference."
            )

    @classmethod
    def get_anthropic_auth(cls) -> str:
        """Get Anthropic authentication credential.

        Returns:
            OAuth token if available, otherwise API key

        Note:
            Prefers OAuth token over API key for better security
        """
        return cls.ANTHROPIC_AUTH_TOKEN or cls.ANTHROPIC_API_KEY

    @classmethod
    def use_openrouter(cls) -> bool:
        """Check if OpenRouter should be used instead of direct Anthropic API."""
        return bool(cls.OPENROUTER_API_KEY)

    @classmethod
    def is_configured(cls) -> bool:
        """Check if all required environment variables are set."""
        try:
            cls.validate()
            return True
        except ValueError:
            return False


# Singleton instance
config = Config()
