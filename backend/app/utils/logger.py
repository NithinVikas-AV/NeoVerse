"""
utils/logger.py — Safe Logger Factory

Returns structlog if installed, otherwise a stdlib-compatible wrapper
that silently accepts structlog-style keyword arguments.
"""

import logging


class _StdlibLoggerWrapper:
    """
    Wraps a stdlib logger to accept structlog-style keyword arguments.
    e.g. log.info("event_name", key=value, key2=value2)
    Formats them as: "event_name key=value key2=value2"
    """
    def __init__(self, logger):
        self._log = logger

    def _fmt(self, event, kwargs):
        if kwargs:
            kv = " ".join(f"{k}={v}" for k, v in kwargs.items())
            return f"{event} {kv}"
        return event

    def info(self, event, **kwargs):
        self._log.info(self._fmt(event, kwargs))

    def warning(self, event, **kwargs):
        self._log.warning(self._fmt(event, kwargs))

    def error(self, event, **kwargs):
        self._log.error(self._fmt(event, kwargs))

    def debug(self, event, **kwargs):
        self._log.debug(self._fmt(event, kwargs))


def get_logger(name: str):
    """
    Returns a structlog logger if available, otherwise a wrapped stdlib logger.
    """
    try:
        import structlog
        return structlog.get_logger(name)
    except ImportError:
        return _StdlibLoggerWrapper(logging.getLogger(name))
