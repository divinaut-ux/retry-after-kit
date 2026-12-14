import unittest
from datetime import datetime, timedelta, timezone
from retry_after_kit import InvalidRetryAfter, RetryAfterTooLong, parse_retry_after, retry_delay

NOW = datetime(1994, 11, 6, 8, 49, 30, tzinfo=timezone.utc)


class ParseTests(unittest.TestCase):
    def test_seconds_and_optional_whitespace(self):
        for value, expected in [("0", 0), ("120", 120), (" \t002\t ", 2)]:
            with self.subTest(value=value):
                self.assertEqual(parse_retry_after(value), expected)

    def test_http_date_wire_formats(self):
        for value in (
            "Sun, 06 Nov 1994 08:49:37 GMT",
            "Sunday, 06-Nov-94 08:49:37 GMT",
            "Sun Nov  6 08:49:37 1994",
        ):
            with self.subTest(value=value):
                self.assertEqual(parse_retry_after(value, now=NOW), 7)

    def test_non_utc_reference(self):
        local_now = NOW.astimezone(timezone(timedelta(hours=2)))
        self.assertEqual(parse_retry_after("Sun, 06 Nov 1994 08:49:37 GMT", now=local_now), 7)

    def test_past_date(self):
        self.assertEqual(parse_retry_after("Sun, 06 Nov 1994 08:49:29 GMT", now=NOW), 0)

    def test_current_time_default(self):
        self.assertEqual(parse_retry_after("Sun, 06 Nov 1994 08:49:29 GMT"), 0)

    def test_invalid_headers(self):
        for value in (
            "", "-1", "+1", "1.5", "1e3", "NaN", "inf", "١٢", "１２", "1, 2",
            "120\r\nX-Test: injected", "120\n", "9" * 513, "9" * 400,
            "Sun, 31 Feb 1994 08:49:37 GMT", "Sun, 06 Nov 1994 25:49:37 GMT",
            "Sun, 06 Nov 1994 08:49:37", "Sun, 06 Nov 1994 08:49:37 +0200",
            "not a date", None, 123,
        ):
            with self.subTest(value=value):
                with self.assertRaises(InvalidRetryAfter):
                    parse_retry_after(value, now=NOW)

    def test_naive_reference_is_programming_error(self):
        with self.assertRaises(ValueError):
            parse_retry_after("1", now=datetime(1994, 11, 6))


class PolicyTests(unittest.TestCase):
    def test_missing_and_malformed_fallback(self):
        for value in (None, "invalid", "-3"):
            with self.subTest(value=value):
                self.assertEqual(retry_delay(value, fallback=2.5), 2.5)

    def test_valid_header_overrides_fallback(self):
        self.assertEqual(retry_delay("12", fallback=2), 12)

    def test_zero_and_exact_limit(self):
        self.assertEqual(retry_delay("0", max_wait=0), 0)
        self.assertEqual(retry_delay("60", max_wait=60), 60)

    def test_long_delay_is_never_shortened(self):
        with self.assertRaises(RetryAfterTooLong):
            retry_delay("61", max_wait=60)

    def test_fallback_obeys_limit(self):
        with self.assertRaises(RetryAfterTooLong):
            retry_delay(None, fallback=2, max_wait=1)

    def test_date_obeys_limit(self):
        with self.assertRaises(RetryAfterTooLong):
            retry_delay("Sun, 06 Nov 1994 08:49:37 GMT", now=NOW, max_wait=6)

    def test_invalid_configuration(self):
        for value in (-1, float("nan"), float("inf"), "bad", None):
            for key in ("fallback", "max_wait"):
                with self.subTest(value=value, key=key):
                    with self.assertRaises(ValueError):
                        retry_delay("1", **{key: value})

    def test_naive_reference_not_hidden_by_fallback(self):
        for value in (None, "bad", "1"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    retry_delay(value, now=datetime(1994, 11, 6))


if __name__ == "__main__":
    unittest.main()
