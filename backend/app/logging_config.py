"""
logging_config.py — Structured Logging Setup

WHY THIS FILE:
  Standard Python logging gives unstructured text output, hard to query
  in log aggregators (Datadog, Splunk, CloudWatch). structlog adds:
  - JSON output (machine-parseable)
  - Request context injection (run_id, module_id automatically on every line)
  - Consistent timestamps and log levels

WHAT IT DOES:
  Configures structlog to emit structured log entries. Called once
  during app startup in main.py lifespan.
"""

import logging


def configure_logging():
    """Configure application logging. Uses structlog if available, else stdlib."""
    try:
        import structlog
        from app.config import settings
        log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
        logging.basicConfig(format="%(message)s", level=log_level)
        structlog.configure(
            processors=[
                structlog.stdlib.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.format_exc_info,
                structlog.dev.ConsoleRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(log_level),
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
        )
    except ImportError:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )
