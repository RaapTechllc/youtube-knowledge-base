"""Supabase client wrapper for YouTube Knowledge Base.

Provides singleton access to Supabase client with connection pooling.
"""

from typing import Optional
from supabase import create_client, Client
from ..config import config


_client: Optional[Client] = None


def get_client() -> Client:
    """Get or create Supabase client singleton.

    Returns:
        Client: Supabase client instance

    Raises:
        ValueError: If Supabase credentials are not configured
    """
    global _client

    if _client is None:
        if not config.SUPABASE_URL or not config.SUPABASE_KEY:
            raise ValueError(
                "Supabase credentials not configured. "
                "Please set SUPABASE_URL and SUPABASE_KEY in your .env file."
            )

        _client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)

    return _client


def reset_client() -> None:
    """Reset the Supabase client singleton.

    Useful for testing or when credentials change.
    """
    global _client
    _client = None
