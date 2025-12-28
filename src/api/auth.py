"""API authentication middleware.

Supports API key authentication via header or query parameter.
"""

from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader, APIKeyQuery
from typing import Optional
import os

# API key sources
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
api_key_query = APIKeyQuery(name="api_key", auto_error=False)


def get_api_key() -> str:
    """Get configured API key from environment."""
    api_key = os.getenv("API_KEY", "")
    if not api_key:
        # Generate a warning but allow API to run without auth in dev
        import warnings
        warnings.warn(
            "No API_KEY set in environment. API is running WITHOUT authentication. "
            "Set API_KEY in .env for production use."
        )
    return api_key


async def verify_api_key(
    api_key_header: Optional[str] = Security(api_key_header),
    api_key_query: Optional[str] = Security(api_key_query),
) -> str:
    """Verify API key from header or query parameter.

    Args:
        api_key_header: API key from X-API-Key header
        api_key_query: API key from api_key query parameter

    Returns:
        Valid API key

    Raises:
        HTTPException: If API key is invalid or missing
    """
    configured_key = get_api_key()

    # If no API key is configured, allow access (dev mode)
    if not configured_key:
        return "dev-mode"

    # Check header first, then query parameter
    provided_key = api_key_header or api_key_query

    if not provided_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key. Provide via X-API-Key header or api_key query parameter."
        )

    if provided_key != configured_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

    return provided_key
