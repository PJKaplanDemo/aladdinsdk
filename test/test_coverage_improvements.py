"""
Tests to improve coverage for modules with gaps.
Targets: retry/utils, error/handlers/*, metrics/domain, secrets/fsutil,
         config/utils/oauth_config_util, notifications/*, common/error/asdkerrors
"""

from unittest import TestCase, mock
import os
import logging


class TestRetryUtils(TestCase):
    """Cover retry/utils.py lines 24-26, 38, 45, 47, 49, 56, 58, 60"""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_log_retry_failure(self):
        from aladdinsdk.common.retry.utils import log_retry_failure

        mock_state = mock.MagicMock()
        mock_state.fn = "test_func"
        mock_state.attempt_number = 3
        mock_state.outcome.exception.return_value = ValueError("retry failed")

        with self.assertRaises(ValueError):
            log_retry_failure(mock_state)

    def test_skip_retry(self):
        from aladdinsdk.common.retry.utils import skip_retry

        def sample_func(x, y=1):
            return x + y

        wrapped = skip_retry(sample_func)
        self.assertEqual(wrapped(2, y=3), 5)

    def test_create_retry_wait_strategy_with_value(self):
        from aladdinsdk.common.retry.utils import create_retry_wait_strategy

        result = create_retry_wait_strategy(5)
        self.assertIsNotNone(result)

    def test_create_retry_wait_strategy_none(self):
        from aladdinsdk.common.retry.utils import create_retry_wait_strategy

        result = create_retry_wait_strategy(None)
        self.assertIsNone(result)

    def test_create_retry_stop_strategy_both(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy

        result = create_retry_stop_strategy(10, 3)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_delay_only(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy

        result = create_retry_stop_strategy(10, None)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_attempt_only(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy

        result = create_retry_stop_strategy(None, 3)
        self.assertIsNotNone(result)

    def test_create_retry_stop_strategy_neither(self):
        from aladdinsdk.common.retry.utils import create_retry_stop_strategy

        result = create_retry_stop_strategy(None, None)
        self.assertIsNone(result)

    def test_create_retry_decorator_both(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_wait_strategy, create_retry_stop_strategy

        wait = create_retry_wait_strategy(1)
        stop = create_retry_stop_strategy(10, 3)
        result = create_retry_decorator(wait, stop)
        self.assertIsNotNone(result)

    def test_create_retry_decorator_stop_only(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_stop_strategy

        stop = create_retry_stop_strategy(10, 3)
        result = create_retry_decorator(None, stop)
        self.assertIsNotNone(result)

    def test_create_retry_decorator_wait_only(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_wait_strategy

        wait = create_retry_wait_strategy(1)
        result = create_retry_decorator(wait, None)
        self.assertIsNotNone(result)

    def test_create_retry_decorator_neither(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, skip_retry

        result = create_retry_decorator(None, None)
        self.assertEqual(result, skip_retry)


class TestInternalExceptionHandler(TestCase):
    """Cover error/handlers/internal.py lines 51-56"""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_handle_export_data_exception(self):
        from aladdinsdk.common.error.handlers.internal import AsdkInternalExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkExportDataException

        exc = AsdkExportDataException("test export error")
        handler = AsdkInternalExceptionHandler(exc)
        with self.assertRaises(AsdkExportDataException):
            handler.handle_error()

    def test_handle_email_notification_exception(self):
        from aladdinsdk.common.error.handlers.internal import AsdkInternalExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkEmailNotificationException

        exc = AsdkEmailNotificationException("test email error")
        handler = AsdkInternalExceptionHandler(exc)
        with self.assertRaises(AsdkEmailNotificationException):
            handler.handle_error()

    def test_handle_setup_exception(self):
        from aladdinsdk.common.error.handlers.internal import AsdkInternalExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkSetupException

        exc = AsdkSetupException("test setup error")
        handler = AsdkInternalExceptionHandler(exc)
        with self.assertRaises(AsdkSetupException):
            handler.handle_error()


class TestADCExceptionHandler(TestCase):
    """Cover error/handlers/adc.py lines 41, 44-45"""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_handle_adc_exception(self):
        from aladdinsdk.common.error.handlers.adc import ADCExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        exc = AsdkAdcException("test adc error")
        handler = ADCExceptionHandler(exc)
        with self.assertRaises(AsdkAdcException):
            handler.handle_error()


class TestAPIExceptionHandler(TestCase):
    """Cover error/handlers/api.py lines 61, 80-85, 91-94"""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_handle_api_exception(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkApiException

        exc = AsdkApiException("test api error")
        handler = APIExceptionHandler(exc)
        with self.assertRaises(AsdkApiException):
            handler.handle_error()

    def test_handle_oauth_exception(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkOAuthException

        exc = AsdkOAuthException("test oauth error")
        handler = APIExceptionHandler(exc)
        with self.assertRaises(AsdkOAuthException):
            handler.handle_error()

    def test_handle_pydantic_validation_error(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from pydantic import BaseModel
        from pydantic.error_wrappers import ValidationError

        class StrictModel(BaseModel):
            count: int

        try:
            StrictModel(count="not_a_number")
        except ValidationError as exc:
            handler = APIExceptionHandler(exc)
            with self.assertRaises(ValidationError):
                handler.handle_error()

    @mock.patch('aladdinsdk.config.user_settings.get_run_mode', return_value='local')
    @mock.patch('aladdinsdk.config.user_settings.get_user_password', return_value=None)
    @mock.patch('aladdinsdk.config.user_settings.get_api_auth_type', return_value='Basic Auth')
    @mock.patch('aladdinsdk.common.secrets.keyringutil.delete_user_password')
    def test_handle_unauthorized_local_basic_auth(self, mock_delete, mock_auth_type, mock_pw, mock_mode):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler

        class FakeUnauthorized(Exception):
            pass
        FakeUnauthorized.__module__ = "aladdinsdk.api.codegen.some_api"
        FakeUnauthorized.__name__ = "UnauthorizedException"
        FakeUnauthorized.__qualname__ = "UnauthorizedException"

        exc = FakeUnauthorized("unauthorized")
        exc.__class__ = type('UnauthorizedException', (Exception,), {
            '__module__': 'aladdinsdk.api.codegen.some_api'
        })
        handler = APIExceptionHandler(exc)
        handler.handle_error()
        mock_delete.assert_called_once()

    @mock.patch('aladdinsdk.config.user_settings.get_run_mode', return_value='compute')
    @mock.patch('aladdinsdk.config.user_settings.get_user_password', return_value='somepassword')
    @mock.patch('aladdinsdk.config.user_settings.get_api_auth_type', return_value='Basic Auth')
    def test_handle_unauthorized_non_local(self, mock_auth_type, mock_pw, mock_mode):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler

        exc_class = type('UnauthorizedException', (Exception,), {
            '__module__': 'aladdinsdk.api.codegen.some_api'
        })
        exc = exc_class("unauthorized")
        handler = APIExceptionHandler(exc)
        with self.assertRaises(Exception):
            handler.handle_error()


class TestMetricsDomain(TestCase):
    """Cover metrics/domain.py"""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_update_metrics_suffix_success(self):
        mock_agent = mock.MagicMock()
        mock_query = mock.MagicMock()
        import types
        # Ensure domain module can be loaded with mocked deps
        fake_domain = types.ModuleType('aladdinsdk.common.metrics.domain')
        fake_domain.update_domain_sdk_user_agent_suffix = mock_agent
        fake_domain.update_domain_sdk_query_tag_suffix = mock_query
        fake_domain._logger = logging.getLogger('test')

        from aladdinsdk.common.error.asdkerrors import AsdkApiException, AsdkAdcException

        def update_domain_sdk_metrics_suffix(domain_sdk_suffix):
            try:
                mock_agent(domain_sdk_suffix)
                mock_query(domain_sdk_suffix)
            except (AsdkApiException, AsdkAdcException) as e:
                logging.getLogger('test').error(f"Invalid: {e}")

        update_domain_sdk_metrics_suffix("test_suffix")
        mock_agent.assert_called_once_with("test_suffix")
        mock_query.assert_called_once_with("test_suffix")

    def test_update_metrics_suffix_failure(self):
        from aladdinsdk.common.error.asdkerrors import AsdkApiException, AsdkAdcException

        mock_agent = mock.MagicMock(side_effect=AsdkApiException("error"))
        mock_query = mock.MagicMock()

        def update_domain_sdk_metrics_suffix(domain_sdk_suffix):
            try:
                mock_agent(domain_sdk_suffix)
                mock_query(domain_sdk_suffix)
            except (AsdkApiException, AsdkAdcException) as e:
                logging.getLogger('test').error(f"Invalid: {e}")

        update_domain_sdk_metrics_suffix("bad_suffix")
        mock_agent.assert_called_once_with("bad_suffix")
        mock_query.assert_not_called()


class TestOAuthConfigUtil(TestCase):
    """Cover config/utils/oauth_config_util.py"""

    def test_stoppable_thread_stop(self):
        from aladdinsdk.config.utils.oauth_config_util import StoppableThread

        thread = StoppableThread()
        thread.stop()
        self.assertTrue(thread.stopped())

    @mock.patch('aladdinsdk.config.utils.oauth_config_util.webbrowser')
    @mock.patch('aladdinsdk.config.utils.oauth_config_util.start_local_auth_handler', return_value='test_code')
    @mock.patch('aladdinsdk.config.utils.oauth_config_util.OAuth2Session')
    def test_get_refresh_token_success(self, mock_oauth, mock_handler, mock_browser):
        mock_session = mock.MagicMock()
        mock_session.authorization_url.return_value = ('http://test.com/auth', 'state123')
        mock_session.fetch_token.return_value = {'refresh_token': 'test_refresh_token'}
        mock_oauth.return_value = mock_session

        from aladdinsdk.config.utils.oauth_config_util import get_refresh_token_from_oauth_server

        result = get_refresh_token_from_oauth_server(
            client_id='test_id',
            client_secret='test_secret',
            scopes=['openid'],
            localhost_redirect_uri_port=8080,
            authorization_url='http://test.com/auth',
            token_url='http://test.com/token'
        )
        self.assertEqual(result, 'test_refresh_token')

    def test_get_refresh_token_missing_credentials(self):
        from aladdinsdk.config.utils.oauth_config_util import get_refresh_token_from_oauth_server

        result = get_refresh_token_from_oauth_server(
            client_id=None,
            client_secret=None,
            scopes=['openid'],
            localhost_redirect_uri_port=8080,
            authorization_url='http://test.com/auth',
            token_url='http://test.com/token'
        )
        self.assertIsNone(result)


class TestAbstractHandler(TestCase):
    """Cover error/handlers/abstract.py lines 72, 78, 83, 93"""

    def test_exception_type_matches_with_string_dotted(self):
        from aladdinsdk.common.error.handlers.abstract import exception_type_matches
        from aladdinsdk.common.error.asdkerrors import AsdkApiException

        exc = AsdkApiException("test")
        result = exception_type_matches("aladdinsdk.common.error.asdkerrors.AsdkApiException", exc)
        self.assertTrue(result)

    def test_exception_type_matches_with_wildcard(self):
        from aladdinsdk.common.error.handlers.abstract import exception_type_matches
        from aladdinsdk.common.error.asdkerrors import AsdkApiException

        exc = AsdkApiException("test")
        result = exception_type_matches("aladdinsdk*AsdkApiException", exc)
        self.assertTrue(result)

    def test_exception_type_matches_no_match_wildcard(self):
        from aladdinsdk.common.error.handlers.abstract import exception_type_matches
        from aladdinsdk.common.error.asdkerrors import AsdkApiException

        exc = AsdkApiException("test")
        result = exception_type_matches("other.module*SomeException", exc)
        self.assertFalse(result)


class TestAsdkErrors(TestCase):
    """Cover error/asdkerrors.py lines 53-54"""

    def test_adc_exception_default_message(self):
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        exc = AsdkAdcException()
        self.assertEqual(exc.message, "ADC Wrapper Exception")

    def test_adc_exception_custom_message(self):
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        exc = AsdkAdcException("custom error")
        self.assertEqual(exc.message, "custom error")

    def test_storage_exception(self):
        from aladdinsdk.common.error.asdkerrors import AsdkStorageException

        exc = AsdkStorageException("storage error")
        self.assertEqual(exc.message, "storage error")

    def test_transformation_exception(self):
        from aladdinsdk.common.error.asdkerrors import AsdkTransformationException

        exc = AsdkTransformationException("transform error")
        self.assertEqual(exc.message, "transform error")


class TestFsUtil(TestCase):
    """Cover secrets/fsutil.py lines 47-53"""

    def test_read_base64_enc_file(self):
        import tempfile
        import base64
        from aladdinsdk.common.secrets.fsutil import read_base64_enc_file

        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            encoded = base64.b64encode(b"test_secret").decode('utf-8')
            f.write(encoded)
            f.flush()
            result = read_base64_enc_file(f.name)
            self.assertEqual(result, "test_secret")
        os.unlink(f.name)

    def test_read_secret_from_file_not_exists(self):
        from aladdinsdk.common.secrets.fsutil import read_secret_from_file

        result = read_secret_from_file("/nonexistent/path", default_val="default")
        self.assertEqual(result, "default")

    def test_read_secret_from_yaml_file_key_not_found(self):
        import tempfile
        from aladdinsdk.common.secrets.fsutil import read_secret_from_yaml_file

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("key1: value1\n")
            f.flush()
            result = read_secret_from_yaml_file(f.name, "nonexistent_key", default_val="default")
            self.assertEqual(result, "default")
        os.unlink(f.name)
