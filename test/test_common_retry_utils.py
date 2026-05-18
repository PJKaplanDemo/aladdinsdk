"""
Unit tests for aladdinsdk/common/retry/utils.py targeting 100% coverage.
"""

from unittest import TestCase
from unittest.mock import MagicMock, patch
import logging

from aladdinsdk.common.retry.utils import (
    log_retry_failure,
    skip_retry,
    create_retry_wait_strategy,
    create_retry_stop_strategy,
    create_retry_decorator,
)
from tenacity import wait_fixed, stop_after_attempt, stop_after_delay


class TestLogRetryFailure(TestCase):
    def test_logs_error_and_raises_exception(self):
        retry_state = MagicMock()
        retry_state.fn = "my_function"
        retry_state.attempt_number = 3
        mock_exception = ValueError("something went wrong")
        retry_state.outcome.exception.return_value = mock_exception

        with patch("aladdinsdk.common.retry.utils._logger") as mock_logger:
            with self.assertRaises(ValueError) as ctx:
                log_retry_failure(retry_state)

            mock_logger.log.assert_called_once_with(
                logging.ERROR,
                'Retrying %s: attempt %s ended with: %s',
                "my_function",
                3,
                retry_state.outcome,
            )
            self.assertEqual(str(ctx.exception), "something went wrong")


class TestSkipRetry(TestCase):
    def test_skip_retry_passes_through_return_value(self):
        def dummy():
            return 42

        wrapped = skip_retry(dummy)
        self.assertEqual(wrapped(), 42)

    def test_skip_retry_passes_args_and_kwargs(self):
        def add(a, b, extra=0):
            return a + b + extra

        wrapped = skip_retry(add)
        self.assertEqual(wrapped(1, 2, extra=10), 13)

    def test_skip_retry_propagates_exceptions(self):
        def failing():
            raise RuntimeError("fail")

        wrapped = skip_retry(failing)
        with self.assertRaises(RuntimeError):
            wrapped()


class TestCreateRetryWaitStrategy(TestCase):
    def test_returns_none_when_wait_fixed_is_none(self):
        result = create_retry_wait_strategy(None)
        self.assertIsNone(result)

    def test_returns_wait_fixed_strategy_when_value_provided(self):
        result = create_retry_wait_strategy(5)
        self.assertIsInstance(result, wait_fixed)


class TestCreateRetryStopStrategy(TestCase):
    def test_both_none_returns_none(self):
        result = create_retry_stop_strategy(None, None)
        self.assertIsNone(result)

    def test_both_provided_returns_combined_strategy(self):
        result = create_retry_stop_strategy(10, 3)
        self.assertIsNotNone(result)

    def test_only_delay_provided(self):
        result = create_retry_stop_strategy(10, None)
        self.assertIsNotNone(result)
        self.assertIsInstance(result, stop_after_delay)

    def test_only_attempt_provided(self):
        result = create_retry_stop_strategy(None, 3)
        self.assertIsNotNone(result)
        self.assertIsInstance(result, stop_after_attempt)


class TestCreateRetryDecorator(TestCase):
    def test_both_strategies_provided(self):
        wait_strategy = wait_fixed(1)
        stop_strategy = stop_after_attempt(3)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)
        self.assertIsNotNone(decorator)
        self.assertNotEqual(decorator, skip_retry)

    def test_only_stop_strategy_provided(self):
        stop_strategy = stop_after_attempt(3)
        decorator = create_retry_decorator(None, stop_strategy)
        self.assertIsNotNone(decorator)
        self.assertNotEqual(decorator, skip_retry)

    def test_only_wait_strategy_provided(self):
        wait_strategy = wait_fixed(1)
        decorator = create_retry_decorator(wait_strategy, None)
        self.assertIsNotNone(decorator)
        self.assertNotEqual(decorator, skip_retry)

    def test_neither_strategy_returns_skip_retry(self):
        decorator = create_retry_decorator(None, None)
        self.assertEqual(decorator, skip_retry)

    def test_decorator_with_both_strategies_retries_and_calls_callback(self):
        wait_strategy = wait_fixed(0)
        stop_strategy = stop_after_attempt(2)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)

        @decorator
        def always_fails():
            raise RuntimeError("always fails")

        with self.assertRaises(RuntimeError) as ctx:
            always_fails()
        self.assertEqual(str(ctx.exception), "always fails")

    def test_decorator_with_only_stop_retries_and_calls_callback(self):
        stop_strategy = stop_after_attempt(2)
        decorator = create_retry_decorator(None, stop_strategy)

        @decorator
        def always_fails():
            raise RuntimeError("stop only")

        with self.assertRaises(RuntimeError) as ctx:
            always_fails()
        self.assertEqual(str(ctx.exception), "stop only")

    def test_decorator_with_only_wait_retries_and_calls_callback(self):
        wait_strategy = wait_fixed(0)
        decorator = create_retry_decorator(wait_strategy, None)

        call_count = 0

        @decorator
        def fails_then_succeeds():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError("not yet")
            return "success"

        result = fails_then_succeeds()
        self.assertEqual(result, "success")
        self.assertEqual(call_count, 3)

    def test_skip_retry_decorator_does_not_retry(self):
        decorator = create_retry_decorator(None, None)

        call_count = 0

        @decorator
        def increment_and_fail():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("no retry")

        with self.assertRaises(RuntimeError):
            increment_and_fail()
        self.assertEqual(call_count, 1)
