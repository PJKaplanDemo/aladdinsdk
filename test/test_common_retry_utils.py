from unittest import TestCase, mock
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
        retry_state = MagicMock()
        retry_state.fn = "test_function"
        retry_state.attempt_number = 3
        test_exception = ValueError("test error")
        retry_state.outcome.exception.return_value = test_exception

        with mock.patch("aladdinsdk.common.retry.utils._logger") as mock_logger:
            with self.assertRaises(ValueError) as ctx:
                log_retry_failure(retry_state)

            mock_logger.log.assert_called_once_with(
                logging.ERROR,
                'Retrying %s: attempt %s ended with: %s',
                "test_function",
                3,
                retry_state.outcome,
            )
            self.assertEqual(str(ctx.exception), "test error")


class TestSkipRetry(TestCase):
    def test_skip_retry_calls_function(self):
        def dummy():
            return 42

        wrapped = skip_retry(dummy)
        self.assertEqual(wrapped(), 42)

    def test_skip_retry_passes_args_and_kwargs(self):
        def dummy(a, b, c=None):
            return (a, b, c)

        wrapped = skip_retry(dummy)
        self.assertEqual(wrapped(1, 2, c=3), (1, 2, 3))

    def test_skip_retry_propagates_exception(self):
        def dummy():
            raise RuntimeError("boom")

        wrapped = skip_retry(dummy)
        with self.assertRaises(RuntimeError):
            wrapped()


class TestCreateRetryWaitStrategy(TestCase):
    def test_returns_none_when_wait_fixed_is_none(self):
        result = create_retry_wait_strategy(None)
        self.assertIsNone(result)

    def test_returns_wait_fixed_when_value_provided(self):
        result = create_retry_wait_strategy(5)
        self.assertIsInstance(result, wait_fixed)


class TestCreateRetryStopStrategy(TestCase):
    def test_both_none_returns_none(self):
        result = create_retry_stop_strategy(None, None)
        self.assertIsNone(result)

    def test_both_provided(self):
        result = create_retry_stop_strategy(30, 5)
        self.assertIsNotNone(result)

    def test_only_attempt_provided(self):
        result = create_retry_stop_strategy(None, 3)
        self.assertIsNotNone(result)

    def test_only_delay_provided(self):
        result = create_retry_stop_strategy(10, None)
        self.assertIsNotNone(result)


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

    def test_decorator_with_both_strategies_works_on_success(self):
        wait_strategy = wait_fixed(0)
        stop_strategy = stop_after_attempt(3)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)

        @decorator
        def succeeds():
            return "ok"

        self.assertEqual(succeeds(), "ok")

    def test_decorator_with_both_strategies_retries_on_failure(self):
        wait_strategy = wait_fixed(0)
        stop_strategy = stop_after_attempt(3)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)

        call_count = 0

        @decorator
        def fails_then_succeeds():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("transient")
            return "recovered"

        self.assertEqual(fails_then_succeeds(), "recovered")
        self.assertEqual(call_count, 2)

    def test_decorator_raises_after_exhausting_retries(self):
        wait_strategy = wait_fixed(0)
        stop_strategy = stop_after_attempt(2)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)

        @decorator
        def always_fails():
            raise RuntimeError("permanent")

        with self.assertRaises(RuntimeError) as ctx:
            always_fails()
        self.assertEqual(str(ctx.exception), "permanent")

    def test_skip_retry_decorator_does_not_retry(self):
        decorator = create_retry_decorator(None, None)

        call_count = 0

        @decorator
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise ValueError("no retry")

        with self.assertRaises(ValueError):
            always_fails()
        self.assertEqual(call_count, 1)
