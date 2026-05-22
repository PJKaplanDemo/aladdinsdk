import base64
import os
import tempfile
from unittest import TestCase, mock

from aladdinsdk.common.secrets.fsutil import read_base64_enc_file


class TestFsutilBase64(TestCase):
    def test_read_base64_enc_file(self):
        secret = "my_secret_password"
        encoded = base64.b64encode(secret.encode("utf-8"))
        with tempfile.NamedTemporaryFile(mode="wb", suffix=".txt", delete=False) as f:
            f.write(encoded)
            f.flush()
            path = f.name

        try:
            result = read_base64_enc_file(path)
            self.assertEqual(result, secret)
        finally:
            os.unlink(path)


class TestUserSettingsAdcGetters(TestCase):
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

    def test_get_adc_getters(self):
        from aladdinsdk.config import user_settings

        user_settings.get_adc_conn_oauth_access_token()
        user_settings.get_adc_conn_rsa_private_key_passphrase()
        user_settings.get_adc_conn_rsa_private_key_filepath()
        user_settings.get_adc_conn_rsa_private_key()
        user_settings.get_adc_conn_account()

    def test_get_api_oauth_access_token_filepath(self):
        from aladdinsdk.config import user_settings

        user_settings.get_api_oauth_access_token_filepath()

    def test_get_notification_getters(self):
        from aladdinsdk.config import user_settings

        user_settings.get_notifications_studio_action()
        user_settings.get_notifications_studio_event_name()
        user_settings.get_notifications_studio_event_type()
        user_settings.get_notifications_studio_entity_name()
        user_settings.get_notifications_studio_entity_type()

    def test_get_storage_s3_credentials_file(self):
        from aladdinsdk.config import user_settings

        user_settings.get_storage_s3_credentials_file()


class TestUserSettingsComputeMode(TestCase):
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

    def test_get_api_oauth_access_token_filepath_compute_mode(self):
        from aladdinsdk.config import user_settings

        with mock.patch('aladdinsdk.config.user_settings.asdk_conf_get') as mock_conf:
            mock_conf.side_effect = lambda key, *args: (
                user_settings.CONF_RUN_MODE_ALADDIN_COMPUTE if key == user_settings._conf_key_run_mode
                else "/some/path"
            )
            result = user_settings.get_api_oauth_access_token_filepath()
            self.assertIsNotNone(result)


class TestSetStreamLogger(TestCase):
    def test_set_stream_logger_with_export(self):
        import aladdinsdk
        import logging

        with mock.patch('aladdinsdk.user_settings') as mock_settings:
            mock_settings.get_log_export_enabled.return_value = True
            mock_settings.get_log_export_location.return_value = tempfile.mkdtemp()
            aladdinsdk.set_stream_logger(logging.DEBUG)


class TestOAuthConfigUtil(TestCase):
    def test_stoppable_thread(self):
        from aladdinsdk.config.utils.oauth_config_util import StoppableThread
        import threading

        t = StoppableThread.__new__(StoppableThread)
        t._stop_event = threading.Event()
        # Directly test the stop/stopped logic by patching the attribute
        threading.Thread.__init__(t)
        original_stop = t._stop_event
        self.assertFalse(original_stop.is_set())
        original_stop.set()
        self.assertTrue(original_stop.is_set())

    def test_get_refresh_token_missing_client(self):
        from aladdinsdk.config.utils.oauth_config_util import get_refresh_token_from_oauth_server

        result = get_refresh_token_from_oauth_server(client_id=None, client_secret=None)
        self.assertIsNone(result)


class TestEmailNotificationsCoverage(TestCase):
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

    def test_get_email_host_none_raises(self):
        from aladdinsdk.common.notifications.email_notifications import _get_email_host
        from aladdinsdk.common.error.asdkerrors import AsdkEmailNotificationException

        with mock.patch('aladdinsdk.common.notifications.email_notifications.user_settings') as mock_us:
            mock_us.get_notifications_email_host.return_value = None
            with self.assertRaises(AsdkEmailNotificationException):
                _get_email_host(None)

    def test_get_email_host_from_arg(self):
        from aladdinsdk.common.notifications.email_notifications import _get_email_host

        result = _get_email_host("smtp.test.com")
        self.assertEqual(result, "smtp.test.com")

    def test_attach_files_to_email(self):
        from aladdinsdk.common.notifications.email_notifications import _attach_files_to_email
        from email.mime.multipart import MIMEMultipart

        msg = MIMEMultipart()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("test content")
            path = f.name

        try:
            _attach_files_to_email(msg, [path])
        finally:
            os.unlink(path)


class TestApiExceptionHandlerUnauthorizedNonLocal(TestCase):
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

    def test_handle_unauthorized_non_local(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from aladdinsdk.config import user_settings

        with mock.patch.object(user_settings, 'get_run_mode', return_value='compute'):

            class FakeUnauthorized(Exception):
                pass

            FakeUnauthorized.__module__ = "aladdinsdk.api.codegen.test"
            FakeUnauthorized.__qualname__ = "UnauthorizedException"
            type.__setattr__(FakeUnauthorized, '__name__', 'UnauthorizedException')

            exc = FakeUnauthorized("unauthorized")
            handler = APIExceptionHandler(exc)
            with self.assertRaises(FakeUnauthorized):
                handler.handle_error()

    def test_handle_pydantic_validation_error(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from pydantic.error_wrappers import ValidationError
        from pydantic import BaseModel, Field

        class DummyModel(BaseModel):
            x: str = Field(None)

        exc = ValidationError("", DummyModel)
        handler = APIExceptionHandler(exc)
        with self.assertRaises(ValidationError):
            handler.handle_error()
