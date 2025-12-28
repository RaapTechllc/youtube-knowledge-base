"""Health monitoring and system checks."""

from typing import Dict, Any
from datetime import datetime, timedelta, timezone
import logging

logger = logging.getLogger(__name__)


def check_database_health() -> Dict[str, Any]:
    """Check database connectivity and status.

    Returns:
        Dict with health status
    """
    from src.db import get_client

    try:
        supabase = get_client()

        # Test connection
        response = supabase.table('niches').select('id').limit(1).execute()

        return {
            'status': 'healthy',
            'database': 'connected',
            'timestamp': datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"[Health] Database check failed: {e}")
        return {
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


def check_pipeline_freshness(max_age_hours: int = 48) -> Dict[str, Any]:
    """Check if pipeline has run recently.

    Args:
        max_age_hours: Maximum acceptable age of last pipeline run

    Returns:
        Dict with freshness status
    """
    from src.db import get_client

    try:
        supabase = get_client()

        # Get most recent pipeline run
        response = supabase.table('pipeline_runs') \
            .select('created_at, command, status') \
            .order('created_at', desc=True) \
            .limit(1) \
            .execute()

        if not response.data:
            return {
                'status': 'warning',
                'message': 'No pipeline runs found',
                'timestamp': datetime.now().isoformat()
            }

        last_run = response.data[0]
        last_run_time = datetime.fromisoformat(last_run['created_at'].replace('Z', '+00:00'))
        age_hours = (datetime.now(timezone.utc) - last_run_time).total_seconds() / 3600

        if age_hours > max_age_hours:
            return {
                'status': 'stale',
                'last_run': last_run_time.isoformat(),
                'age_hours': round(age_hours, 2),
                'message': f'Pipeline last ran {round(age_hours, 1)}h ago (threshold: {max_age_hours}h)',
                'timestamp': datetime.now().isoformat()
            }
        else:
            return {
                'status': 'fresh',
                'last_run': last_run_time.isoformat(),
                'age_hours': round(age_hours, 2),
                'message': f'Pipeline ran {round(age_hours, 1)}h ago',
                'timestamp': datetime.now().isoformat()
            }

    except Exception as e:
        logger.error(f"[Health] Freshness check failed: {e}")
        return {
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


def check_nugget_extraction_rate() -> Dict[str, Any]:
    """Check nugget extraction performance.

    Returns:
        Dict with extraction stats
    """
    from src.db import get_client

    try:
        supabase = get_client()

        # Get total videos and processed count
        videos_response = supabase.table('videos').select('id, processed').execute()
        total_videos = len(videos_response.data)
        processed_videos = len([v for v in videos_response.data if v.get('processed')])

        # Get total nuggets
        nuggets_response = supabase.table('nuggets').select('id').execute()
        total_nuggets = len(nuggets_response.data)

        # Calculate extraction rate
        extraction_rate = (processed_videos / total_videos * 100) if total_videos > 0 else 0
        avg_nuggets_per_video = (total_nuggets / processed_videos) if processed_videos > 0 else 0

        status = 'healthy' if extraction_rate > 50 else 'warning'

        return {
            'status': status,
            'total_videos': total_videos,
            'processed_videos': processed_videos,
            'extraction_rate': round(extraction_rate, 2),
            'total_nuggets': total_nuggets,
            'avg_nuggets_per_video': round(avg_nuggets_per_video, 2),
            'timestamp': datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"[Health] Extraction rate check failed: {e}")
        return {
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


def run_health_checks() -> Dict[str, Any]:
    """Run all health checks.

    Returns:
        Dict with all health check results
    """
    logger.info("[Health] Running health checks...")

    results = {
        'overall_status': 'healthy',
        'checks': {
            'database': check_database_health(),
            'pipeline_freshness': check_pipeline_freshness(),
            'extraction_rate': check_nugget_extraction_rate()
        },
        'timestamp': datetime.now().isoformat()
    }

    # Determine overall status
    unhealthy_checks = [
        name for name, check in results['checks'].items()
        if check['status'] in ['unhealthy', 'error', 'stale']
    ]

    if unhealthy_checks:
        results['overall_status'] = 'unhealthy'
        results['unhealthy_checks'] = unhealthy_checks

    logger.info(f"[Health] Status: {results['overall_status']}")

    return results


def send_health_alert_if_needed(admin_emails: list = None):
    """Send health alert if system is unhealthy.

    Args:
        admin_emails: List of admin email addresses
    """
    from src.automation.notifications import send_error_notification

    health = run_health_checks()

    if health['overall_status'] == 'unhealthy' and admin_emails:
        try:
            send_error_notification(
                error_message=f"Health checks failed: {health.get('unhealthy_checks', [])}",
                pipeline_stage='health_monitoring',
                recipients=admin_emails,
                details=health['checks']
            )
            logger.info("[Health] Alert sent to admins")
        except Exception as e:
            logger.error(f"[Health] Failed to send alert: {e}")
