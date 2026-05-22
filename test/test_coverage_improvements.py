"""
Additional tests to improve code coverage to 95%+.
Targets: retry/utils, error handlers, notifications, exports, secrets, config.
"""
from unittest import TestCase, mock
import os
import logging
from test.resources.testutils import utils


class TestRetryUtils(TestCase):
    """Cover retry/utils.py: log_retry_failure, create_retry_wait_strategy,
    create_retry_stop_strategy, create_retry_decorator."""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_log_retry_failure(self):
        from aladdinsdk.common.retry.utils import log_retry_failure
        retry_state = mock.MagicMock()
        retry_state.fn = "test_fn"
        retry_state.attempt_number = 3
        retry_state.outcome.exception.return_value = ValueError("test error")
        with self.assertRaises(ValueError):
            log_retry_failure(retry_state)

    def test_skip_retry(self):
        from aladdinsdk.common.retry.utils import skip_retry

        def sample_fn(x):
            return x * 2
        wrapped = skip_retry(sample_fn)
        self.assertEqual(wrapped(5), 10)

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

    def test_create_retry_decorator_wait_only(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_wait_strategy
        wait = create_retry_wait_strategy(1)
        result = create_retry_decorator(wait, None)
        self.assertIsNotNone(result)

    def test_create_retry_decorator_stop_only(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, create_retry_stop_strategy
        stop = create_retry_stop_strategy(10, 3)
        result = create_retry_decorator(None, stop)
        self.assertIsNotNone(result)

    def test_create_retry_decorator_neither(self):
        from aladdinsdk.common.retry.utils import create_retry_decorator, skip_retry
        result = create_retry_decorator(None, None)
        self.assertEqual(result, skip_retry)


class TestErrorHandlerInternal(TestCase):
    """Cover error/handlers/internal.py: email notification and unhandled branches."""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_handle_error_email_notification_exception(self):
        from aladdinsdk.common.error.handlers.internal import AsdkInternalExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkEmailNotificationException

        exc = AsdkEmailNotificationException("test email error")
        handler = AsdkInternalExceptionHandler(exc)
        with self.assertRaises(AsdkEmailNotificationException):
            handler.handle_error()

    def test_handle_error_setup_exception(self):
        from aladdinsdk.common.error.handlers.internal import AsdkInternalExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkSetupException

        exc = AsdkSetupException("test setup error")
        handler = AsdkInternalExceptionHandler(exc)
        with self.assertRaises(AsdkSetupException):
            handler.handle_error()


class TestErrorHandlerApi(TestCase):
    """Cover error/handlers/api.py: oauth, pydantic handler branches."""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_handle_oauth_exception(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkOAuthException

        exc = AsdkOAuthException("test oauth error")
        handler = APIExceptionHandler(exc)
        with self.assertRaises(AsdkOAuthException):
            handler.handle_error()

    def test_handle_api_exception(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from aladdinsdk.common.error.asdkerrors import AsdkApiException

        exc = AsdkApiException("test api error")
        handler = APIExceptionHandler(exc)
        with self.assertRaises(AsdkApiException):
            handler.handle_error()

    def test_handle_pydantic_validation_error(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from pydantic import BaseModel, Field
        from pydantic.error_wrappers import ValidationError

        class DummyModel(BaseModel):
            name: str = Field(...)

        exc = None
        try:
            DummyModel()
        except ValidationError as e:
            exc = e

        handler = APIExceptionHandler(exc)
        with self.assertRaises(ValidationError):
            handler.handle_error()

    def test_handle_unauthorized_exception_local_basic_auth(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from aladdinsdk.config import user_settings

        # Create a mock exception that matches the wildcard pattern
        exc = mock.MagicMock()
        type(exc).__name__ = "UnauthorizedException"
        type(exc).__module__ = "aladdinsdk.api.codegen.platform.infrastructure.token.v1.token.exceptions"

        handler = APIExceptionHandler(exc)

        with mock.patch.object(user_settings, 'get_run_mode', return_value=user_settings.CONF_RUN_MODE_LOCAL), \
             mock.patch.object(user_settings, 'get_user_password', return_value=None), \
             mock.patch.object(user_settings, 'get_api_auth_type', return_value=user_settings.CONF_API_AUTH_TYPE_BASIC_AUTH), \
             mock.patch('aladdinsdk.common.error.handlers.api.keyringutil') as mock_keyring:
            handler.handle_error()
            mock_keyring.delete_user_password.assert_called_once()


class TestEmailNotificationsAdditional(TestCase):
    """Cover email_notifications.py: host from settings, attachments."""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
            "ASDK_DEFAULTWEBSERVER": "http://dummy.dws.com"
        })
        cls.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_get_email_host_from_settings(self):
        from aladdinsdk.common.notifications.email_notifications import _get_email_host
        from aladdinsdk.common.error.asdkerrors import AsdkEmailNotificationException

        # host is None, settings returns None -> exception
        with mock.patch('aladdinsdk.common.notifications.email_notifications.user_settings') as mock_settings:
            mock_settings.get_notifications_email_host.return_value = None
            with self.assertRaises(AsdkEmailNotificationException):
                _get_email_host(None)

    def test_get_email_host_from_settings_returns_value(self):
        from aladdinsdk.common.notifications.email_notifications import _get_email_host

        with mock.patch('aladdinsdk.common.notifications.email_notifications.user_settings') as mock_settings:
            mock_settings.get_notifications_email_host.return_value = "smtp.example.com"
            result = _get_email_host(None)
            self.assertEqual(result, "smtp.example.com")

    def test_attach_files_to_email_success(self):
        from aladdinsdk.common.notifications.email_notifications import _attach_files_to_email
        from email.mime.multipart import MIMEMultipart
        import tempfile

        email_msg = MIMEMultipart()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("test content")
            temp_path = f.name

        try:
            _attach_files_to_email(email_msg, [temp_path])
        finally:
            os.unlink(temp_path)

    def test_attach_files_to_email_failure(self):
        from aladdinsdk.common.notifications.email_notifications import _attach_files_to_email
        from aladdinsdk.common.error.asdkerrors import AsdkEmailNotificationException
        from email.mime.multipart import MIMEMultipart

        email_msg = MIMEMultipart()
        with self.assertRaises(AsdkEmailNotificationException):
            _attach_files_to_email(email_msg, ["/nonexistent/path/file.txt"])


class TestExportsEdgeCases(TestCase):
    """Cover export_csv.py line 42, export_excel.py line 41."""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_export_csv_unsupported_type(self):
        from aladdinsdk.common.exports.export_csv import export_data
        from aladdinsdk.common.error.asdkerrors import AsdkExportDataException

        with mock.patch('aladdinsdk.common.exports.export_csv.data_parse_util.input_data_to_dataframe', return_value=object()):
            with self.assertRaises(AsdkExportDataException):
                export_data(object(), "/tmp/test.csv")

    def test_export_excel_unsupported_type(self):
        from aladdinsdk.common.exports.export_excel import export_data
        from aladdinsdk.common.error.asdkerrors import AsdkExportDataException

        with mock.patch('aladdinsdk.common.exports.export_excel.data_parse_util.input_data_to_dataframe', return_value=object()):
            with self.assertRaises(AsdkExportDataException):
                export_data(object(), "/tmp/test.xlsx")


class TestValidateFileUtilEdge(TestCase):
    """Cover validate_file_util.py: OSError branch (line 55), overwrite config type error (line 76)."""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_validate_overwrite_data_config_invalid_type(self):
        from aladdinsdk.common.exports.utils.validate_file_util import _validate_overwrite_data_config
        from aladdinsdk.common.error.asdkerrors import AsdkExportDataException

        with mock.patch('aladdinsdk.common.exports.utils.validate_file_util.get_overwrite_data_flag', return_value="invalid"):
            with self.assertRaises(AsdkExportDataException):
                _validate_overwrite_data_config(None)

    def test_validate_file_os_error(self):
        from aladdinsdk.common.exports.utils.validate_file_util import validate_file_and_path
        from aladdinsdk.common.error.asdkerrors import AsdkExportDataException

        with self.assertRaises(AsdkExportDataException):
            validate_file_and_path("/nonexistent_dir/test.txt")


class TestSecretsEdgeCases(TestCase):
    """Cover fsutil.py: read_base64_enc_file (lines 47-53)."""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_read_base64_enc_file(self):
        from aladdinsdk.common.secrets.fsutil import read_base64_enc_file
        import tempfile
        import base64

        content = base64.b64encode(b"test_secret").decode()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(content)
            temp_path = f.name

        try:
            result = read_base64_enc_file(temp_path)
            self.assertEqual(result, "test_secret")
        finally:
            os.unlink(temp_path)


class TestKeyringUtilEdge(TestCase):
    """Cover keyringutil.py lines 149, 153-158."""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_is_keyring_available_false(self):
        from aladdinsdk.common.secrets import keyringutil

        original_available = keyringutil._keyring_available
        original_keyring = keyringutil._keyring
        try:
            keyringutil._keyring_available = False
            keyringutil._keyring = None
            with mock.patch('importlib.import_module', side_effect=Exception("no keyring")):
                result = keyringutil._is_keyring_available()
                self.assertFalse(result)
        finally:
            keyringutil._keyring_available = original_available
            keyringutil._keyring = original_keyring

    def test_is_keyring_available_no_keyring_backend(self):
        from aladdinsdk.common.secrets import keyringutil

        original_available = keyringutil._keyring_available
        original_keyring = keyringutil._keyring
        try:
            keyringutil._keyring_available = False
            keyringutil._keyring = None
            mock_keyring = mock.MagicMock()
            mock_keyring.get_keyring.return_value = None
            with mock.patch('importlib.import_module', return_value=mock_keyring):
                result = keyringutil._is_keyring_available()
                self.assertFalse(result)
        finally:
            keyringutil._keyring_available = original_available
            keyringutil._keyring = original_keyring


class TestApiRegistryEdge(TestCase):
    """Cover api/registry.py lines 106-112."""

    @classmethod
    def setUpClass(cls):
        cls.env_patcher = mock.patch.dict(os.environ, {
            "ASDK_USER_CONFIG_FILE": "test/resources/testdata/sample_user_settings_all_values_set.yaml",
        })
        cls.env_patcher.start()
        utils.reload_modules()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.env_patcher.stop()

    def test_get_api_names_with_plugins(self):
        from aladdinsdk.api.registry import get_api_names
        names = get_api_names()
        self.assertIsInstance(names, list)
        self.assertGreater(len(names), 0)
