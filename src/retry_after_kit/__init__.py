"""Parse Retry-After without performing requests or sleeping."""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

__all__ = ["InvalidRetryAfter", "RetryAfterTooLong", "parse_retry_after", "retry_delay"]
__version__ = "0.1.0"
_SECONDS = re.compile(r"[0-9]+", re.ASCII)


class InvalidRetryAfter(ValueError):
    """The header is neither delay-seconds nor a valid HTTP date."""


class RetryAfterTooLong(ValueError):
    """The server's delay exceeds the caller's permitted waiting time."""


def _nonnegative_finite(value: float, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite nonnegative number") from exc
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{name} must be a finite nonnegative number")
    return result


def parse_retry_after(value: str, *, now: datetime | None = None) -> float:
    """Return seconds to wait, accepting delay-seconds and HTTP dates.

    Past dates return zero. Date calculations require an aware now;
    omission uses current UTC time. Inputs longer than 512 characters
    or containing line breaks are rejected.
    """
    if not isinstance(value, str):
        raise InvalidRetryAfter("Retry-After must be a string")
    if now is not None and (now.tzinfo is None or now.utcoffset() is None):
        raise ValueError("now must be timezone-aware")
    if len(value) > 512 or "\r" in value or "\n" in value:
        raise InvalidRetryAfter("Retry-After is too long or contains a line break")
    header = value.strip(" \t")
    if _SECONDS.fullmatch(header):
        try:
            delay = float(header)
        except (ValueError, OverflowError) as exc:
            raise InvalidRetryAfter("Retry-After delay is too large") from exc
        if not math.isfinite(delay):
            raise InvalidRetryAfter("Retry-After delay is too large")
        return delay

    formats = (
        r"[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT",
        r"[A-Z][a-z]+, [0-9]{2}-[A-Z][a-z]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT",
        r"[A-Z][a-z]{2} [A-Z][a-z]{2} (?: [0-9]|[0-9]{2}) [0-9]{2}:[0-9]{2}:[0-9]{2} [0-9]{4}",
    )
    if not any(re.fullmatch(pattern, header, flags=re.ASCII) for pattern in formats):
        raise InvalidRetryAfter("Expected delay-seconds or an HTTP date")
    try:
        target = parsedate_to_datetime(header)
    except (TypeError, ValueError, OverflowError) as exc:
        raise InvalidRetryAfter("Invalid HTTP date") from exc
    if target.tzinfo is None:
        target = target.replace(tzinfo=timezone.utc)
    reference = now if now is not None else datetime.now(timezone.utc)
    return max(0.0, (target - reference).total_seconds())


def retry_delay(
    value: str | None,
    *,
    fallback: float = 1.0,
    max_wait: float = 60.0,
    now: datetime | None = None,
) -> float:
    """Use fallback for absent/invalid headers; reject waits above max_wait.

    Never shorten a server's requested wait. Callers decide whether retrying
    the original request is safe and how many attempts to make.
    """
    fallback = _nonnegative_finite(fallback, "fallback")
    max_wait = _nonnegative_finite(max_wait, "max_wait")
    if now is not None and (now.tzinfo is None or now.utcoffset() is None):
        raise ValueError("now must be timezone-aware")
    if value is None:
        delay = fallback
    else:
        try:
            delay = parse_retry_after(value, now=now)
        except InvalidRetryAfter:
            delay = fallback
    if delay > max_wait:
        raise RetryAfterTooLong(f"Requested delay {delay:g}s exceeds max_wait {max_wait:g}s")
    return delay
