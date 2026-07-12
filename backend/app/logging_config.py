import logging
import logging.handlers
import os
import json
from pathlib import Path


class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            'timestamp': self.formatTime(record),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        if hasattr(record, 'extra') and isinstance(record.extra, dict):
            log_data.update(record.extra)
        return json.dumps(log_data)


def setup_logging():
    log_level = os.getenv('LOG_LEVEL', 'INFO')

    # Create logs directory if it doesn't exist
    logs_dir = Path('logs')
    logs_dir.mkdir(exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Clear any existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Console handler with JSON formatting
    console_handler = logging.StreamHandler()
    json_formatter = JsonFormatter()
    console_handler.setFormatter(json_formatter)
    root_logger.addHandler(console_handler)

    # File handler for errors (rotating)
    error_handler = logging.handlers.RotatingFileHandler(
        logs_dir / 'errors.log',
        maxBytes=10_000_000,  # 10MB
        backupCount=5
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(json_formatter)
    root_logger.addHandler(error_handler)

    # File handler for all logs (rotating)
    all_handler = logging.handlers.RotatingFileHandler(
        logs_dir / 'app.log',
        maxBytes=10_000_000,  # 10MB
        backupCount=5
    )
    all_handler.setLevel(logging.DEBUG)
    all_handler.setFormatter(json_formatter)
    root_logger.addHandler(all_handler)

    return root_logger


logger = setup_logging()
