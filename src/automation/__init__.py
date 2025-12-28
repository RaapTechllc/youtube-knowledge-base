"""Automation module for scheduled pipeline execution."""

from .pipeline import run_full_pipeline
from .scheduler import start_scheduler

__all__ = ["run_full_pipeline", "start_scheduler"]
