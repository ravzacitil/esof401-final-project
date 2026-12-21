"""Structured JSON logging.

Every log line is a single JSON object, so Loki (or any log tool) can
filter by fields such as "level" or "path" instead of parsing free text.
"""
import json
import logging
import os
import sys
from datetime import datetime, timezone

STUDENT_NAME = os.getenv("STUDENT_NAME", "Name Surname")
STUDENT_ID = os.getenv("STUDENT_ID", "000000000")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            "student": f"{STUDENT_NAME} ({STUDENT_ID})",
        }
        # Extra fields passed with logger.info("...", extra={"fields": {...}})
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def setup_logging() -> logging.Logger:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("todo-app")
    logger.handlers = [handler]
    logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))
    logger.propagate = False
    return logger
