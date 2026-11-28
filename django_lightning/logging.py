"""Structured logging helpers."""

from __future__ import annotations

import datetime as dt
import logging

import msgspec

# Attributes present on every LogRecord; anything else was passed via `extra=`.
_STANDARD_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", None, None).__dict__) | {
    "message",
    "asctime",
    "taskName",
}


class JsonFormatter(logging.Formatter):
    """Format log records as one JSON object per line.

    Emits ``time`` (UTC, ISO 8601), ``level``, ``logger`` and ``message``, plus
    ``exception`` when present and any fields passed with ``extra=``. One object
    per line is what log shippers and cloud log viewers parse natively.
    """

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "time": dt.datetime.fromtimestamp(record.created, dt.UTC).isoformat(
                timespec="milliseconds"
            ),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        payload.update(
            {
                key: value
                for key, value in record.__dict__.items()
                if key not in _STANDARD_ATTRS and not key.startswith("_")
            }
        )
        try:
            return msgspec.json.encode(payload).decode()
        except (TypeError, msgspec.EncodeError):
            return msgspec.json.encode({k: str(v) for k, v in payload.items()}).decode()
