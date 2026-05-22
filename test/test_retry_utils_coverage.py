from unittest import TestCase, mock
import os

from aladdinsdk.common.retry.utils import (
    create_retry_decorator,
    create_retry_stop_strategy,
    create_retry_wait_strategy,
    log_retry_failure,
    skip_retry,
)


class TestRetryUtils(TestCase):
    def test_skip_retry(self):
        def sample_func(x):
            return x * 2

        wrapped = skip_retry(sample_func)
        self.assertEqual(wrapped(5), 10)

    def test_create_retry_wait_strategy_none(self):
        result = create_retry_wait_strategy(None)
        self.assertIsNone(result)

    def test_create_retry_wait_strategy_with_value(self):
        result = create_retry_wait_strategy(5)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_both_none(self):
        result = create_retry_stop_strategy(None, None)
        self.assertIsNone(result)

    def test_create_retry_stop_strategy_delay_only(self):
        result = create_retry_stop_strategy(10, None)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_attempt_only(self):
        result = create_retry_stop_strategy(None, 3)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_both(self):
        result = create_retry_stop_strategy(10, 3)
        self.assertIsNotNone(result)

    def test_create_retry_decorator_both_none(self):
        result = create_retry_decorator(None, None)
        self.assertEqual(result, skip_retry)

    def test_create_retry_decorator_wait_only(self):
        wait = create_retry_wait_strategy(1)
        result = create_retry_decorator(wait, None)
        self.assertIsNotNone(result)

    def test_create_retry_decorator_stop_only(self):
        stop = create_retry_stop_strategy(10, 3)
        result = create_retry_decorator(None, stop)
        self.assertIsNotNone(result)

    def test_create_retry_decorator_both(self):
        wait = create_retry_wait_strategy(1)
        stop = create_retry_stop_strategy(10, 3)
        result = create_retry_decorator(wait, stop)
        self.assertIsNotNone(result)

    def test_log_retry_failure(self):
        mock_state = mock.MagicMock()
        mock_state.fn = "test_func"
        mock_state.attempt_number = 3
        mock_state.outcome.exception.return_value = ValueError("test error")

        with self.assertRaises(ValueError):
            log_retry_failure(mock_state)
