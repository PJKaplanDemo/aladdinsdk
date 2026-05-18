from unittest import TestCase
from unittest.mock import MagicMock
import logging

from aladdinsdk.common.retry.utils import (
    log_retry_failure,
    skip_retry,
    create_retry_wait_strategy,
    create_retry_stop_strategy,
    create_retry_decorator,
)
from tenacity import wait_fixed, stop_after_attempt


class TestLogRetryFailure(TestCase):
    def test_logs_error_and_raises_exception(self):
        exc = ValueError("test error")
        retry_state = MagicMock()
        retry_state.fn = "my_func"
        retry_state.attempt_number = 3
        retry_state.outcome.exception.return_value = exc

        with self.assertLogs("aladdinsdk.common.retry.utils", level=logging.ERROR) as cm:
            with self.assertRaises(ValueError) as ctx:
                log_retry_failure(retry_state)

        self.assertIs(ctx.exception, exc)
        self.assertIn("my_func", cm.output[0])
        self.assertIn("3", cm.output[0])


class TestSkipRetry(TestCase):
    def test_skip_retry_calls_function(self):
        def dummy(x, y):
            return x + y

        wrapped = skip_retry(dummy)
        self.assertEqual(wrapped(2, 3), 5)

    def test_skip_retry_passes_kwargs(self):
        def dummy(a, b=10):
            return a * b

        wrapped = skip_retry(dummy)
        self.assertEqual(wrapped(3, b=5), 15)


class TestCreateRetryWaitStrategy(TestCase):
    def test_returns_none_when_input_is_none(self):
        result = create_retry_wait_strategy(None)
        self.assertIsNone(result)

    def test_returns_wait_fixed_when_value_provided(self):
        result = create_retry_wait_strategy(5)
        self.assertIsInstance(result, type(wait_fixed(5)))


class TestCreateRetryStopStrategy(TestCase):
    def test_both_delay_and_attempt_set(self):
        result = create_retry_stop_strategy(10, 3)
        self.assertIsNotNone(result)

    def test_only_attempt_set(self):
        result = create_retry_stop_strategy(None, 3)
        self.assertIsNotNone(result)

    def test_only_delay_set(self):
        result = create_retry_stop_strategy(10, None)
        self.assertIsNotNone(result)

    def test_neither_set(self):
        result = create_retry_stop_strategy(None, None)
        self.assertIsNone(result)


class TestCreateRetryDecorator(TestCase):
    def test_both_wait_and_stop_set(self):
        wait_strategy = wait_fixed(1)
        stop_strategy = stop_after_attempt(2)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)
        self.assertIsNotNone(decorator)
        self.assertNotEqual(decorator, skip_retry)

    def test_only_stop_set(self):
        stop_strategy = stop_after_attempt(2)
        decorator = create_retry_decorator(None, stop_strategy)
        self.assertIsNotNone(decorator)
        self.assertNotEqual(decorator, skip_retry)

    def test_only_wait_set(self):
        wait_strategy = wait_fixed(1)
        decorator = create_retry_decorator(wait_strategy, None)
        self.assertIsNotNone(decorator)
        self.assertNotEqual(decorator, skip_retry)

    def test_neither_set_returns_skip_retry(self):
        decorator = create_retry_decorator(None, None)
        self.assertIs(decorator, skip_retry)

    def test_decorator_with_both_strategies_works(self):
        wait_strategy = wait_fixed(0)
        stop_strategy = stop_after_attempt(1)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)

        @decorator
        def always_succeeds():
            return "ok"

        self.assertEqual(always_succeeds(), "ok")

    def test_decorator_with_only_stop_works(self):
        stop_strategy = stop_after_attempt(1)
        decorator = create_retry_decorator(None, stop_strategy)

        @decorator
        def always_succeeds():
            return "ok"

        self.assertEqual(always_succeeds(), "ok")

    def test_decorator_with_only_wait_works(self):
        wait_strategy = wait_fixed(0)
        decorator = create_retry_decorator(wait_strategy, None)

        @decorator
        def always_succeeds():
            return "ok"

        self.assertEqual(always_succeeds(), "ok")

    def test_skip_retry_decorator_works(self):
        decorator = create_retry_decorator(None, None)

        @decorator
        def always_succeeds():
            return "ok"

        self.assertEqual(always_succeeds(), "ok")
