"""Webhook endpoints for external integrations."""

from fastapi import APIRouter, Request, Depends, HTTPException, BackgroundTasks
from typing import Dict, Any
from urllib.parse import urlparse
import httpx
import logging

from src.api.auth import verify_api_key
from src.db import get_client
from src.digest.generator import generate_digest

router = APIRouter()
logger = logging.getLogger(__name__)

# Allowlist of valid webhook domains
ALLOWED_WEBHOOK_DOMAINS = {
    "hooks.slack.com",
    "discord.com",
    "discordapp.com",
}

# Strict timeout for webhook requests (in seconds)
WEBHOOK_TIMEOUT = 10.0


def validate_webhook_url(url: str, service: str) -> None:
    """Validate webhook URL to prevent SSRF attacks.

    Args:
        url: The webhook URL to validate
        service: The service name (slack, discord) for error messages

    Raises:
        HTTPException: If URL is invalid or not from an allowed domain
    """
    if not url:
        raise HTTPException(
            status_code=400,
            detail=f"Missing 'webhook_url' in request body"
        )

    # Parse URL
    try:
        parsed = urlparse(url)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid webhook URL format"
        )

    # Enforce HTTPS
    if parsed.scheme != "https":
        raise HTTPException(
            status_code=400,
            detail=f"Webhook URL must use HTTPS protocol"
        )

    # Check domain is in allowlist
    hostname = parsed.hostname
    if not hostname or hostname.lower() not in ALLOWED_WEBHOOK_DOMAINS:
        raise HTTPException(
            status_code=400,
            detail=f"Webhook URL must be from an allowed domain: {', '.join(ALLOWED_WEBHOOK_DOMAINS)}"
        )

    # Additional validation: URL should have a path
    if not parsed.path or parsed.path == "/":
        raise HTTPException(
            status_code=400,
            detail=f"Webhook URL missing path component"
        )

    # Prevent localhost/private IP abuse
    if hostname in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        raise HTTPException(
            status_code=400,
            detail=f"Webhook URL cannot point to localhost"
        )


@router.post("/slack")
async def slack_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    niche: str = "ai",
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Send digest to Slack webhook.

    Generates a digest and posts it to a Slack webhook URL.

    Args:
        request: Request containing Slack webhook configuration
        niche: Niche for digest generation
        background_tasks: FastAPI background tasks

    Returns:
        Status message
    """
    try:
        body = await request.json()
        webhook_url = body.get('webhook_url')

        # Validate webhook URL for security
        validate_webhook_url(webhook_url, "Slack")

        # Generate digest
        result = generate_digest(niche=niche, preview=True)

        # Format for Slack
        slack_message = {
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"📰 {niche.upper()} Weekly Digest"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*{result['nugget_count']} insights* from this week\n\n"
                    }
                },
                {
                    "type": "divider"
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": result['content'][:2900]  # Slack has a 3000 char limit
                    }
                }
            ]
        }

        # Send to Slack in background
        background_tasks.add_task(send_to_slack, webhook_url, slack_message)

        return {
            "success": True,
            "message": "Digest will be sent to Slack",
            "nugget_count": result['nugget_count']
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in Slack webhook: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/discord")
async def discord_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    niche: str = "ai",
    api_key: str = Depends(verify_api_key)
) -> Dict[str, Any]:
    """Send digest to Discord webhook.

    Generates a digest and posts it to a Discord webhook URL.

    Args:
        request: Request containing Discord webhook configuration
        niche: Niche for digest generation
        background_tasks: FastAPI background tasks

    Returns:
        Status message
    """
    try:
        body = await request.json()
        webhook_url = body.get('webhook_url')

        # Validate webhook URL for security
        validate_webhook_url(webhook_url, "Discord")

        # Generate digest
        result = generate_digest(niche=niche, preview=True)

        # Format for Discord
        discord_message = {
            "embeds": [{
                "title": f"📰 {niche.upper()} Weekly Digest",
                "description": result['content'][:2000],  # Discord has a 2000 char limit for description
                "color": 5814783,  # Blue color
                "fields": [
                    {
                        "name": "Insights",
                        "value": str(result['nugget_count']),
                        "inline": True
                    }
                ]
            }]
        }

        # Send to Discord in background
        background_tasks.add_task(send_to_discord, webhook_url, discord_message)

        return {
            "success": True,
            "message": "Digest will be sent to Discord",
            "nugget_count": result['nugget_count']
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in Discord webhook: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


async def send_to_slack(webhook_url: str, message: Dict[str, Any]):
    """Send message to Slack webhook with security controls."""
    timeout = httpx.Timeout(WEBHOOK_TIMEOUT, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        try:
            response = await client.post(
                webhook_url,
                json=message,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            logger.info(f"Successfully sent message to Slack")
        except httpx.TimeoutException:
            logger.error(f"Timeout sending to Slack webhook")
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error sending to Slack: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Error sending to Slack: {e}")


async def send_to_discord(webhook_url: str, message: Dict[str, Any]):
    """Send message to Discord webhook with security controls."""
    timeout = httpx.Timeout(WEBHOOK_TIMEOUT, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        try:
            response = await client.post(
                webhook_url,
                json=message,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            logger.info(f"Successfully sent message to Discord")
        except httpx.TimeoutException:
            logger.error(f"Timeout sending to Discord webhook")
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error sending to Discord: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Error sending to Discord: {e}")
