from unittest import TestCase, mock
import logging
import os
from test.resources.testutils import utils
from tenacity import wait_fixed, stop_after_attempt, stop_after_delay


class TestRetry(TestCase):
    @classmethod
    def setUpClass(self):
        self.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
            })
        self.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(self):
        super().tearDownClass()
        self.env_patcher.stop()

    def setUp(self) -> None:
        class TestConfiguration(object):
            def __init__(self):
                self.api_key = {}
        self.test_configuration = TestConfiguration()

    def test_API_retry_without_exception(self):
        from aladdinsdk.common.retry import api_retry

        @api_retry.api_retry
        def dummy_without_exception():
            return True

        result = dummy_without_exception()

        self.assertEqual(result, True)

    def test_API_retry_with_exception(self):
        from aladdinsdk.common.retry import api_retry

        @api_retry.api_retry
        def dummy_with_exception():
            raise Exception("fail in retry")

        try:
            result = dummy_with_exception()
        except Exception as e:
            result = e.args[0]

        self.assertEqual(result, "fail in retry")

    def test_ADC_retry_without_exception(self):
        from aladdinsdk.common.retry import adc_retry

        @adc_retry.adc_retry
        def dummy_without_exception():
            return True

        result = dummy_without_exception()

        self.assertEqual(result, True)

    def test_ADC_retry_with_exception(self):
        from aladdinsdk.common.retry import adc_retry

        @adc_retry.adc_retry
        def dummy_with_exception():
            raise Exception("fail in retry")

        try:
            result = dummy_with_exception()
        except Exception as e:
            result = e.args[0]

        self.assertEqual(result, "fail in retry")


class TestRetryUtils(TestCase):
    """Tests for the utility functions in aladdinsdk.common.retry.utils."""

    def test_create_retry_wait_strategy_with_value(self):
        from aladdinsdk.common.retry.utils import create_retry_wait_strategy
        result = create_retry_wait_strategy(2)
        self.assertIsNotNone(result)
        self.assertIsInstance(result, wait_fixed)

    def test_create_retry_wait_strategy_with_none(self):
        from aladdinsdk.common.retry.utils import create_retry_wait_strategy
        result = create_retry_wait_strategy(None)
        self.assertIsNone(result)

    def test_create_retry_stop_strategy_both_set(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy
        result = create_retry_stop_strategy(10, 5)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_only_attempt(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy
        result = create_retry_stop_strategy(None, 5)
        self.assertIsNotNone(result)
        self.assertIsInstance(result, stop_after_attempt)

    def test_create_retry_stop_strategy_only_delay(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy
        result = create_retry_stop_strategy(10, None)
        self.assertIsNotNone(result)
        self.assertIsInstance(result, stop_after_delay)

    def test_create_retry_stop_strategy_both_none(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy
        result = create_retry_stop_strategy(None, None)
        self.assertIsNone(result)

    def test_create_retry_decorator_both_strategies(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_wait_strategy, create_retry_stop_strategy
        wait_strategy = create_retry_wait_strategy(1)
        stop_strategy = create_retry_stop_strategy(10, 3)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)
        self.assertIsNotNone(decorator)
        self.assertTrue(callable(decorator))

    def test_create_retry_decorator_only_stop(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_stop_strategy
        stop_strategy = create_retry_stop_strategy(None, 3)
        decorator = create_retry_decorator(None, stop_strategy)
        self.assertIsNotNone(decorator)
        self.assertTrue(callable(decorator))

    def test_create_retry_decorator_only_wait(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_wait_strategy
        wait_strategy = create_retry_wait_strategy(1)
        decorator = create_retry_decorator(wait_strategy, None)
        self.assertIsNotNone(decorator)
        self.assertTrue(callable(decorator))

    def test_create_retry_decorator_neither_strategy(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, skip_retry
        decorator = create_retry_decorator(None, None)
        self.assertEqual(decorator, skip_retry)

    def test_skip_retry_passes_through(self):
        from aladdinsdk.common.retry.utils import skip_retry

        @skip_retry
        def dummy_func(x, y):
            return x + y

        self.assertEqual(dummy_func(2, 3), 5)

    def test_skip_retry_propagates_exception(self):
        from aladdinsdk.common.retry.utils import skip_retry

        @skip_retry
        def failing_func():
            raise ValueError("skip retry error")

        with self.assertRaises(ValueError) as ctx:
            failing_func()
        self.assertEqual(str(ctx.exception), "skip retry error")

    def test_log_retry_failure(self):
        from aladdinsdk.common.retry.utils import log_retry_failure

        mock_outcome = mock.MagicMock()
        mock_outcome.exception.return_value = Exception("retry exhausted")

        mock_retry_state = mock.MagicMock()
        mock_retry_state.fn = "test_function"
        mock_retry_state.attempt_number = 3
        mock_retry_state.outcome = mock_outcome

        with self.assertRaises(Exception) as ctx:
            log_retry_failure(mock_retry_state)
        self.assertEqual(str(ctx.exception), "retry exhausted")

    def test_log_retry_failure_logs_error(self):
        from aladdinsdk.common.retry.utils import log_retry_failure

        mock_outcome = mock.MagicMock()
        mock_outcome.exception.return_value = RuntimeError("test error")

        mock_retry_state = mock.MagicMock()
        mock_retry_state.fn = "my_function"
        mock_retry_state.attempt_number = 2
        mock_retry_state.outcome = mock_outcome

        with mock.patch("aladdinsdk.common.retry.utils._logger") as mock_logger:
            with self.assertRaises(RuntimeError):
                log_retry_failure(mock_retry_state)
            mock_logger.log.assert_called_once_with(
                logging.ERROR,
                'Retrying %s: attempt %s ended with: %s',
                "my_function", 2, mock_outcome
            )

    def test_retry_decorator_with_both_strategies_success(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_wait_strategy, create_retry_stop_strategy
        wait_strategy = create_retry_wait_strategy(0)
        stop_strategy = create_retry_stop_strategy(None, 3)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)

        @decorator
        def succeeding_func():
            return "success"

        self.assertEqual(succeeding_func(), "success")

    def test_retry_decorator_with_both_strategies_exhaustion(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_wait_strategy, create_retry_stop_strategy
        wait_strategy = create_retry_wait_strategy(0)
        stop_strategy = create_retry_stop_strategy(None, 2)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)

        call_count = 0

        @decorator
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise Exception("always fails")

        with self.assertRaises(Exception) as ctx:
            always_fails()
        self.assertEqual(str(ctx.exception), "always fails")
        self.assertEqual(call_count, 2)

    def test_retry_decorator_only_stop_success(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_stop_strategy
        stop_strategy = create_retry_stop_strategy(None, 3)
        decorator = create_retry_decorator(None, stop_strategy)

        @decorator
        def succeeding_func():
            return "ok"

        self.assertEqual(succeeding_func(), "ok")

    def test_retry_decorator_only_stop_exhaustion(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_stop_strategy
        stop_strategy = create_retry_stop_strategy(None, 2)
        decorator = create_retry_decorator(None, stop_strategy)

        call_count = 0

        @decorator
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("stop only fail")

        with self.assertRaises(RuntimeError) as ctx:
            always_fails()
        self.assertEqual(str(ctx.exception), "stop only fail")
        self.assertEqual(call_count, 2)

    def test_retry_decorator_only_wait_success(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_wait_strategy
        wait_strategy = create_retry_wait_strategy(0)
        decorator = create_retry_decorator(wait_strategy, None)

        @decorator
        def succeeding_func():
            return "wait ok"

        self.assertEqual(succeeding_func(), "wait ok")

    def test_retry_decorator_with_transient_failure(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_wait_strategy, create_retry_stop_strategy
        wait_strategy = create_retry_wait_strategy(0)
        stop_strategy = create_retry_stop_strategy(None, 5)
        decorator = create_retry_decorator(wait_strategy, stop_strategy)

        call_count = 0

        @decorator
        def eventually_succeeds():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("transient failure")
            return "recovered"

        result = eventually_succeeds()
        self.assertEqual(result, "recovered")
        self.assertEqual(call_count, 3)
