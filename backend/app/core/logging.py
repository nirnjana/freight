import logging
import sys
from asgi_correlation_id import correlation_id
from pythonjsonlogger import jsonlogger

class CorrelationIdFilter(logging.Filter):
    """Injects correlation ID into the log record."""
    def filter(self, record):
        record.correlation_id = correlation_id.get() or "no-cors-id"
        return True

def setup_logging():
    """Sets up Python logging to emit JSON tailored for Loki/Promtail"""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Remove any existing handlers
    for handler in logger.handlers:
        logger.removeHandler(handler)

    logHandler = logging.StreamHandler(sys.stdout)
    # Define exact keys we want extracted by Loki
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(correlation_id)s %(message)s",
        rename_fields={
            "levelname": "level",
            "asctime": "timestamp"
        }
    )
    
    logHandler.setFormatter(formatter)
    logger.addHandler(logHandler)
    logger.addFilter(CorrelationIdFilter())
    
    # Silence overly verbose loggers from libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    
    return logger
