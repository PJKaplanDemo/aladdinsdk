from unittest import TestCase, mock
import os
from test.resources.testutils import utils


class TestRetryUtils(TestCase):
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

    def test_log_retry_failure(self):
        from aladdinsdk.common.retry.utils import log_retry_failure

        mock_retry_state = mock.MagicMock()
        mock_retry_state.fn = "test_function"
        mock_retry_state.attempt_number = 3
        mock_outcome = mock.MagicMock()
        mock_outcome.exception.return_value = ValueError("test error")
        mock_retry_state.outcome = mock_outcome

        with self.assertRaises(ValueError):
            log_retry_failure(mock_retry_state)

    def test_skip_retry(self):
        from aladdinsdk.common.retry.utils import skip_retry

        def sample_func(x, y):
            return x + y

        wrapped = skip_retry(sample_func)
        self.assertEqual(wrapped(2, 3), 5)

    def test_create_retry_wait_strategy_with_value(self):
        from aladdinsdk.common.retry.utils import create_retry_wait_strategy

        result = create_retry_wait_strategy(5)
        self.assertIsNotNone(result)

    def test_create_retry_wait_strategy_none(self):
        from aladdinsdk.common.retry.utils import create_retry_wait_strategy

        result = create_retry_wait_strategy(None)
        self.assertIsNone(result)

    def test_create_retry_stop_strategy_both_set(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy

        result = create_retry_stop_strategy(10, 3)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_only_delay(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy

        result = create_retry_stop_strategy(10, None)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_only_attempt(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy

        result = create_retry_stop_strategy(None, 3)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_both_none(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy

        result = create_retry_stop_strategy(None, None)
        self.assertIsNone(result)

    def test_create_retry_decorator_both_strategies(self):
        from aladdinsdk.common.retry.utils import (
            create_retry_decorator, create_retry_wait_strategy, create_retry_stop_strategy
        )

        wait = create_retry_wait_strategy(1)
        stop = create_retry_stop_strategy(10, 3)
        decorator = create_retry_decorator(wait, stop)
        self.assertIsNotNone(decorator)

    def test_create_retry_decorator_only_stop(self):
        from aladdinsdk.common.retry.utils import (
            create_retry_decorator, create_retry_stop_strategy
        )

        stop = create_retry_stop_strategy(10, 3)
        decorator = create_retry_decorator(None, stop)
        self.assertIsNotNone(decorator)

    def test_create_retry_decorator_only_wait(self):
        from aladdinsdk.common.retry.utils import (
            create_retry_decorator, create_retry_wait_strategy
        )

        wait = create_retry_wait_strategy(1)
        decorator = create_retry_decorator(wait, None)
        self.assertIsNotNone(decorator)

    def test_create_retry_decorator_neither(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, skip_retry

        decorator = create_retry_decorator(None, None)
        self.assertEqual(decorator, skip_retry)
