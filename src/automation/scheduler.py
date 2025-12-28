"""Automated scheduler for pipeline execution.

Runs pipeline on configurable intervals (12-48 hours).
"""

import time
import schedule
import logging
import os
from typing import List, Optional
from datetime import datetime
from pathlib import Path

# Ensure logs directory exists
Path("logs").mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scheduler.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def run_scheduled_pipeline(
    niche: str = "ai",
    days: int = 7,
    send_email: bool = True,
    email_recipients: Optional[List[str]] = None,
    admin_emails: Optional[List[str]] = None
):
    """Execute scheduled pipeline run.

    Args:
        niche: Niche to process
        days: Days to look back
        send_email: Whether to send digest email
        email_recipients: Digest recipients
        admin_emails: Admin emails for error notifications
    """
    from src.automation.pipeline import run_pipeline_with_retry
    from src.automation.notifications import send_error_notification

    logger.info(f"[Scheduler] Starting scheduled pipeline run for niche: {niche}")

    try:
        result = run_pipeline_with_retry(
            niche=niche,
            days=days,
            send_email=send_email,
            email_recipients=email_recipients,
            max_retries=2
        )

        if result['success']:
            logger.info(f"[Scheduler] Pipeline completed successfully")
        else:
            logger.warning(f"[Scheduler] Pipeline completed with errors: {result['errors']}")

            # Send error notification to admins
            if admin_emails:
                send_error_notification(
                    error_message="Pipeline completed with errors",
                    pipeline_stage="full_pipeline",
                    recipients=admin_emails,
                    details=result
                )

    except Exception as e:
        logger.error(f"[Scheduler] Pipeline failed: {e}")

        # Send error notification
        if admin_emails:
            try:
                send_error_notification(
                    error_message=str(e),
                    pipeline_stage="full_pipeline",
                    recipients=admin_emails,
                    details={'error': str(e), 'timestamp': datetime.now().isoformat()}
                )
            except Exception as notify_error:
                logger.error(f"[Scheduler] Failed to send error notification: {notify_error}")


def run_health_check_job(admin_emails: Optional[List[str]] = None):
    """Execute scheduled health check.

    Args:
        admin_emails: Admin emails for alerts
    """
    from src.automation.health import send_health_alert_if_needed

    logger.info("[Scheduler] Running health check")
    send_health_alert_if_needed(admin_emails=admin_emails)


def start_scheduler():
    """Start the automated scheduler.

    Reads configuration from environment variables:
    - SCHEDULE_INTERVAL_HOURS: Hours between pipeline runs (default: 24)
    - SCHEDULE_TIME: Specific time to run (e.g., "09:00") or None for interval
    - HEALTH_CHECK_INTERVAL_HOURS: Hours between health checks (default: 6)
    - EMAIL_RECIPIENTS: Comma-separated digest recipients
    - ADMIN_EMAILS: Comma-separated admin emails
    """
    # Read config from environment
    schedule_interval = int(os.getenv('SCHEDULE_INTERVAL_HOURS', '24'))
    schedule_time = os.getenv('SCHEDULE_TIME')  # e.g., "09:00"
    health_check_interval = int(os.getenv('HEALTH_CHECK_INTERVAL_HOURS', '6'))

    email_recipients = os.getenv('EMAIL_RECIPIENTS', '').split(',')
    email_recipients = [e.strip() for e in email_recipients if e.strip()]

    admin_emails = os.getenv('ADMIN_EMAILS', '').split(',')
    admin_emails = [e.strip() for e in admin_emails if e.strip()]

    niche = os.getenv('PIPELINE_NICHE', 'ai')
    days = int(os.getenv('PIPELINE_DAYS', '7'))
    send_email = os.getenv('SEND_DIGEST_EMAIL', 'true').lower() == 'true'

    logger.info(f"[Scheduler] Starting scheduler...")
    logger.info(f"[Scheduler] Pipeline niche: {niche}")
    logger.info(f"[Scheduler] Pipeline interval: {schedule_interval}h")
    logger.info(f"[Scheduler] Health check interval: {health_check_interval}h")
    logger.info(f"[Scheduler] Email recipients: {len(email_recipients)}")
    logger.info(f"[Scheduler] Admin emails: {len(admin_emails)}")

    # Schedule pipeline runs
    if schedule_time:
        # Run at specific time daily
        schedule.every().day.at(schedule_time).do(
            run_scheduled_pipeline,
            niche=niche,
            days=days,
            send_email=send_email,
            email_recipients=email_recipients,
            admin_emails=admin_emails
        )
        logger.info(f"[Scheduler] Scheduled daily pipeline at {schedule_time}")
    else:
        # Run every N hours
        schedule.every(schedule_interval).hours.do(
            run_scheduled_pipeline,
            niche=niche,
            days=days,
            send_email=send_email,
            email_recipients=email_recipients,
            admin_emails=admin_emails
        )
        logger.info(f"[Scheduler] Scheduled pipeline every {schedule_interval} hours")

    # Schedule health checks
    schedule.every(health_check_interval).hours.do(
        run_health_check_job,
        admin_emails=admin_emails
    )
    logger.info(f"[Scheduler] Scheduled health checks every {health_check_interval} hours")

    # Run initial health check
    logger.info("[Scheduler] Running initial health check...")
    run_health_check_job(admin_emails=admin_emails)

    # Main scheduler loop
    logger.info("[Scheduler] Scheduler started. Waiting for scheduled jobs...")

    while True:
        try:
            schedule.run_pending()
            time.sleep(60)  # Check every minute

        except KeyboardInterrupt:
            logger.info("[Scheduler] Scheduler stopped by user")
            break

        except Exception as e:
            logger.error(f"[Scheduler] Error in scheduler loop: {e}")
            time.sleep(60)  # Continue despite errors


if __name__ == "__main__":
    start_scheduler()
