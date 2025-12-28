"""Email notifications via Resend API.

Sends digest emails and error notifications.
"""

from typing import List, Dict, Any, Optional
import os
import httpx
import logging

logger = logging.getLogger(__name__)


def send_digest_email(
    content: str,
    niche: str,
    recipients: List[str],
    from_email: Optional[str] = None
) -> Dict[str, Any]:
    """Send weekly digest via Resend API.

    Args:
        content: Markdown digest content
        niche: Niche name
        recipients: List of recipient email addresses
        from_email: Sender email (defaults to env var)

    Returns:
        Dict with email send result

    Raises:
        ValueError: If RESEND_API_KEY not set
        httpx.HTTPError: If email send fails
    """
    api_key = os.getenv('RESEND_API_KEY')
    if not api_key:
        raise ValueError("RESEND_API_KEY environment variable not set")

    if from_email is None:
        from_email = os.getenv('RESEND_FROM_EMAIL', 'noreply@yourdomain.com')

    # Convert markdown to HTML (simple conversion)
    html_content = markdown_to_html(content)

    # Prepare email data
    email_data = {
        "from": from_email,
        "to": recipients,
        "subject": f"{niche.title()} Creator Insights - This Week's Top Nuggets",
        "html": html_content,
        "text": content  # Fallback plain text
    }

    # Send via Resend API
    try:
        with httpx.Client() as client:
            response = client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json=email_data,
                timeout=30.0
            )
            response.raise_for_status()

            result = response.json()
            logger.info(f"[Email] Sent digest to {len(recipients)} recipients. ID: {result.get('id')}")
            return result

    except httpx.HTTPError as e:
        logger.error(f"[Email] Failed to send: {e}")
        raise


def send_error_notification(
    error_message: str,
    pipeline_stage: str,
    recipients: List[str],
    details: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Send error notification email.

    Args:
        error_message: Error description
        pipeline_stage: Which stage failed (ingest/extract/digest)
        recipients: List of admin email addresses
        details: Additional error details

    Returns:
        Dict with email send result
    """
    api_key = os.getenv('RESEND_API_KEY')
    if not api_key:
        raise ValueError("RESEND_API_KEY environment variable not set")

    from_email = os.getenv('RESEND_FROM_EMAIL', 'noreply@yourdomain.com')

    # Format error email
    html_content = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
            .error {{ background-color: #fee; padding: 15px; border-left: 4px solid #c00; }}
            .details {{ background-color: #f5f5f5; padding: 10px; margin-top: 10px; }}
        </style>
    </head>
    <body>
        <h2>❌ YouTube Knowledge Base - Pipeline Error</h2>
        <div class="error">
            <h3>Stage: {pipeline_stage}</h3>
            <p><strong>Error:</strong> {error_message}</p>
        </div>
        <div class="details">
            <h4>Details:</h4>
            <pre>{details or 'No additional details'}</pre>
        </div>
        <p><em>Timestamp: {__import__('datetime').datetime.now().isoformat()}</em></p>
    </body>
    </html>
    """

    email_data = {
        "from": from_email,
        "to": recipients,
        "subject": f"⚠️ Pipeline Error: {pipeline_stage}",
        "html": html_content
    }

    try:
        with httpx.Client() as client:
            response = client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json=email_data,
                timeout=30.0
            )
            response.raise_for_status()

            result = response.json()
            logger.info(f"[Email] Sent error notification. ID: {result.get('id')}")
            return result

    except httpx.HTTPError as e:
        logger.error(f"[Email] Failed to send error notification: {e}")
        raise


def markdown_to_html(markdown: str) -> str:
    """Convert markdown to HTML (simple implementation).

    Args:
        markdown: Markdown content

    Returns:
        HTML string

    Note:
        This is a basic converter. For production, consider using a library like markdown2.
    """
    html = markdown

    # Headers
    html = html.replace('# ', '<h1>').replace('\n\n', '</h1>\n\n')
    html = html.replace('## ', '<h2>').replace('\n\n', '</h2>\n\n')
    html = html.replace('### ', '<h3>').replace('\n', '</h3>\n')

    # Bold
    import re
    html = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', html)

    # Lists
    html = re.sub(r'^\- (.*)$', r'<li>\1</li>', html, flags=re.MULTILINE)
    html = html.replace('<li>', '<ul><li>').replace('</li>\n\n', '</li></ul>\n\n')

    # Blockquotes
    html = re.sub(r'^> (.*)$', r'<blockquote>\1</blockquote>', html, flags=re.MULTILINE)

    # Line breaks
    html = html.replace('\n\n', '<br><br>')

    # Wrap in HTML
    return f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px; }}
            h1 {{ color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }}
            h2 {{ color: #555; margin-top: 30px; }}
            h3 {{ color: #666; }}
            blockquote {{ border-left: 4px solid #ddd; padding-left: 15px; color: #666; font-style: italic; }}
            ul {{ padding-left: 20px; }}
            li {{ margin-bottom: 8px; }}
            a {{ color: #007bff; text-decoration: none; }}
            a:hover {{ text-decoration: underline; }}
        </style>
    </head>
    <body>
        {html}
    </body>
    </html>
    """
