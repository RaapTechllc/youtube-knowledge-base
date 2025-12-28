"""Webhook endpoints for external integrations."""

from fastapi import APIRouter, Request, Depends, HTTPException, BackgroundTasks
from typing import Dict, Any
import httpx

from src.api.auth import verify_api_key
from src.db import get_client
from src.digest.generator import generate_digest

router = APIRouter()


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

        if not webhook_url:
            raise HTTPException(
                status_code=400,
                detail="Missing 'webhook_url' in request body"
            )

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
        raise HTTPException(status_code=500, detail=str(e))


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

        if not webhook_url:
            raise HTTPException(
                status_code=400,
                detail="Missing 'webhook_url' in request body"
            )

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
        raise HTTPException(status_code=500, detail=str(e))


async def send_to_slack(webhook_url: str, message: Dict[str, Any]):
    """Send message to Slack webhook."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(webhook_url, json=message)
            response.raise_for_status()
        except Exception as e:
            print(f"Error sending to Slack: {e}")


async def send_to_discord(webhook_url: str, message: Dict[str, Any]):
    """Send message to Discord webhook."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(webhook_url, json=message)
            response.raise_for_status()
        except Exception as e:
            print(f"Error sending to Discord: {e}")
