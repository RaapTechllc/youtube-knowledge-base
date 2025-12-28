"""API authentication middleware.

Supports API key authentication via X-API-Key header only.
Query parameter authentication has been removed to prevent key leakage in logs/URLs.
"""

from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from typing import Optional
import os
import logging

logger = logging.getLogger(__name__)

# API key source (header only - query params disabled for security)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def is_development() -> bool:
    """Check if running in development mode."""
    env = os.getenv("ENVIRONMENT", os.getenv("APP_ENV", "production")).lower()
    return env in ("development", "dev", "local")


def get_api_key() -> str:
    """Get configured API key from environment.

    Returns:
        API key from environment

    Raises:
        RuntimeError: If API_KEY is not set in production mode
    """
    api_key = os.getenv("API_KEY", "")

    if not api_key:
        if is_development():
            logger.warning(
                "No API_KEY set in environment. Running in DEVELOPMENT mode without authentication. "
                "Set ENVIRONMENT=production and API_KEY in .env for production use."
            )
            return ""
        else:
            raise RuntimeError(
                "API_KEY is required in production mode. "
                "Set API_KEY in your .env file or set ENVIRONMENT=development for local testing."
            )

    return api_key


async def verify_api_key(
    api_key_header: Optional[str] = Security(api_key_header),
) -> str:
    """Verify API key from X-API-Key header.

    Args:
        api_key_header: API key from X-API-Key header

    Returns:
        Valid API key

    Raises:
        HTTPException: If API key is invalid or missing
    """
    configured_key = get_api_key()

    # Development mode: allow access without authentication
    if not configured_key and is_development():
        logger.debug("Development mode: allowing unauthenticated access")
        return "dev-mode"

    # Production mode: require authentication
    if not api_key_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key. Provide via X-API-Key header.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    if api_key_header != configured_key:
        logger.warning(f"Invalid API key attempt from header")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    return api_key_header
