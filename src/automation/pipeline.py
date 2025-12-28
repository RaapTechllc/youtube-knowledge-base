"""Automated pipeline orchestration.

Runs full pipeline: ingest → extract → digest → email
"""

from typing import Dict, Any, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def run_full_pipeline(
    niche: str = "ai",
    days: int = 7,
    send_email: bool = True,
    email_recipients: List[str] = None
) -> Dict[str, Any]:
    """Run complete automated pipeline.

    Args:
        niche: Niche to process
        days: Days to look back for ingestion
        send_email: Whether to send digest email
        email_recipients: List of email addresses

    Returns:
        Dict with pipeline stats and results
    """
    from src.ingest.pipeline import ingest_niche
    from src.extract.pipeline import extract_from_niche
    from src.digest.generator import generate_digest
    from src.automation.notifications import send_digest_email

    results = {
        'niche': niche,
        'timestamp': datetime.now().isoformat(),
        'stages': {},
        'errors': []
    }

    try:
        # Stage 1: Ingest
        logger.info(f"[Pipeline] Starting ingestion for niche: {niche}")
        ingest_stats = ingest_niche(niche=niche, days=days, dry_run=False)
        results['stages']['ingest'] = {
            'status': 'success',
            'stats': ingest_stats
        }
        logger.info(f"[Pipeline] Ingestion complete: {ingest_stats}")

    except Exception as e:
        logger.error(f"[Pipeline] Ingestion failed: {e}")
        results['stages']['ingest'] = {
            'status': 'failed',
            'error': str(e)
        }
        results['errors'].append(f"Ingestion: {e}")

    try:
        # Stage 2: Extract
        logger.info(f"[Pipeline] Starting extraction for niche: {niche}")
        extract_stats = extract_from_niche(niche=niche, limit=None, dry_run=False)
        results['stages']['extract'] = {
            'status': 'success',
            'stats': extract_stats
        }
        logger.info(f"[Pipeline] Extraction complete: {extract_stats}")

    except Exception as e:
        logger.error(f"[Pipeline] Extraction failed: {e}")
        results['stages']['extract'] = {
            'status': 'failed',
            'error': str(e)
        }
        results['errors'].append(f"Extraction: {e}")

    try:
        # Stage 3: Generate Digest
        logger.info(f"[Pipeline] Generating digest for niche: {niche}")
        digest_result = generate_digest(niche=niche, week_of=None, preview=False)
        results['stages']['digest'] = {
            'status': 'success',
            'digest_id': digest_result['digest_id'],
            'nugget_count': digest_result['nugget_count']
        }
        logger.info(f"[Pipeline] Digest generated: {digest_result['nugget_count']} nuggets")

        # Stage 4: Send Email (if enabled)
        if send_email and email_recipients:
            logger.info(f"[Pipeline] Sending digest email to {len(email_recipients)} recipients")
            email_result = send_digest_email(
                content=digest_result['content'],
                niche=niche,
                recipients=email_recipients
            )
            results['stages']['email'] = {
                'status': 'success',
                'sent_to': len(email_recipients),
                'email_id': email_result.get('id')
            }
            logger.info(f"[Pipeline] Email sent successfully")

    except Exception as e:
        logger.error(f"[Pipeline] Digest/Email failed: {e}")
        results['stages']['digest'] = {
            'status': 'failed',
            'error': str(e)
        }
        results['errors'].append(f"Digest/Email: {e}")

    # Overall status
    results['success'] = len(results['errors']) == 0
    results['completed_at'] = datetime.now().isoformat()

    return results


def run_pipeline_with_retry(
    niche: str = "ai",
    max_retries: int = 2,
    **kwargs
) -> Dict[str, Any]:
    """Run pipeline with retry logic.

    Args:
        niche: Niche to process
        max_retries: Maximum retry attempts
        **kwargs: Additional arguments for run_full_pipeline

    Returns:
        Pipeline results
    """
    for attempt in range(max_retries + 1):
        try:
            logger.info(f"[Pipeline] Attempt {attempt + 1}/{max_retries + 1}")
            result = run_full_pipeline(niche=niche, **kwargs)

            if result['success']:
                return result
            else:
                logger.warning(f"[Pipeline] Attempt {attempt + 1} had errors: {result['errors']}")

        except Exception as e:
            logger.error(f"[Pipeline] Attempt {attempt + 1} failed: {e}")

            if attempt < max_retries:
                logger.info(f"[Pipeline] Retrying...")
            else:
                logger.error(f"[Pipeline] All retry attempts exhausted")
                raise

    return {'success': False, 'errors': ['All retry attempts failed']}
