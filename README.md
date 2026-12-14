# retry-after-kit

Dependency-free Python library for parsing HTTP Retry-After headers with explicit wait limits. MIT licensed. Requires Python 3.10+.

**Status:** new, experimental project. No external adoption or production use is claimed. Version 0.1.0 is a development version, not a published PyPI release.

## Install from source

```sh
python -m pip install .
```

## Usage

```python
from retry_after_kit import parse_retry_after, retry_delay, RetryAfterTooLong

assert parse_retry_after("120") == 120.0
assert retry_delay(None, fallback=2) == 2.0
try:
    seconds = retry_delay("300", max_wait=60)
except RetryAfterTooLong:
    pass  # Defer the job rather than retrying before the server allows.
```

`parse_retry_after(value, *, now=None)` returns a nonnegative float or raises `InvalidRetryAfter`. `retry_delay(value, *, fallback=1, max_wait=60, now=None)` uses fallback for absent/invalid headers and raises `RetryAfterTooLong` when the selected wait exceeds the limit. `now` must be timezone-aware.

No requests, sleeping, retry loops, or jitter are performed. The caller must enforce idempotency, attempt limits and a total time budget.

## Limitations

Supports delay-seconds and the three HTTP-date shapes. Obsolete two-digit years use Python's century interpretation; the HTTP rolling 50-year rule is not implemented. Weekday/date agreement is not validated. Large integer values may lose float precision. Dates in the past return zero. Line breaks and inputs longer than 512 characters are rejected. Keep max_wait modest and account for clock skew.

## Development

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

See CONTRIBUTING.md, SECURITY.md, ROADMAP.md and LICENSE. The initial implementation was prepared with AI assistance; maintainers are responsible for reviewing and validating changes.
