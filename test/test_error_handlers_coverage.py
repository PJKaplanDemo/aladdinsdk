from unittest import TestCase, mock
import os

from aladdinsdk.common.error.asdkerrors import (
    AsdkAdcException,
    AsdkApiException,
    AsdkExportDataException,
    AsdkEmailNotificationException,
    AsdkOAuthException,
    AsdkSetupException,
)
from aladdinsdk.common.error.handlers.abstract import (
    AbstractAsdkExceptionHandler,
    AsdkErrorCode,
    exception_type_matches,
)


class TestAbstractAsdkExceptionHandler(TestCase):
    def test_asdk_error_codes(self):
        self.assertIsNotNone(AsdkErrorCode.AE000)
        self.assertIsNotNone(AsdkErrorCode.AE001)
        self.assertIsNotNone(AsdkErrorCode.AE002)
        self.assertIsNotNone(AsdkErrorCode.AE003)
        self.assertIsNotNone(AsdkErrorCode.AE004)

    def test_exception_type_matches_with_string_dotted(self):
        exc = AsdkApiException("test")
        result = exception_type_matches(
            "aladdinsdk.common.error.asdkerrors.AsdkApiException", exc
        )
        self.assertTrue(result)

    def test_exception_type_matches_with_wildcard(self):
        exc = AsdkApiException("test")
        result = exception_type_matches("aladdinsdk.common*AsdkApiException", exc)
        self.assertTrue(result)


class TestAdcExceptionHandler(TestCase):
    def test_handle_error_raises(self):
        from aladdinsdk.common.error.handlers.adc import ADCExceptionHandler

        exc = AsdkAdcException("test adc error")
        handler = ADCExceptionHandler(exc)
        with self.assertRaises(AsdkAdcException):
            handler.handle_error()

    def test_supported_exception_modules(self):
        from aladdinsdk.common.error.handlers.adc import ADCExceptionHandler

        self.assertIn(AsdkAdcException, ADCExceptionHandler.supported_exception_modules)

    def test_error_code(self):
        from aladdinsdk.common.error.handlers.adc import ADCExceptionHandler

        self.assertEqual(ADCExceptionHandler.error_code, AsdkErrorCode.AE003)


class TestInternalExceptionHandler(TestCase):
    def test_handle_export_data_exception(self):
        from aladdinsdk.common.error.handlers.internal import AsdkInternalExceptionHandler

        exc = AsdkExportDataException("export error")
        handler = AsdkInternalExceptionHandler(exc)
        with self.assertRaises(AsdkExportDataException):
            handler.handle_error()

    def test_handle_email_notification_exception(self):
        from aladdinsdk.common.error.handlers.internal import AsdkInternalExceptionHandler

        exc = AsdkEmailNotificationException("email error")
        handler = AsdkInternalExceptionHandler(exc)
        with self.assertRaises(AsdkEmailNotificationException):
            handler.handle_error()

    def test_handle_setup_exception(self):
        from aladdinsdk.common.error.handlers.internal import AsdkInternalExceptionHandler

        exc = AsdkSetupException("setup error")
        handler = AsdkInternalExceptionHandler(exc)
        with self.assertRaises(AsdkSetupException):
            handler.handle_error()


class TestApiExceptionHandler(TestCase):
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

    def test_handle_oauth_exception(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler

        exc = AsdkOAuthException("oauth error")
        handler = APIExceptionHandler(exc)
        with self.assertRaises(AsdkOAuthException):
            handler.handle_error()

    def test_handle_api_exception(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler

        exc = AsdkApiException("api error")
        handler = APIExceptionHandler(exc)
        with self.assertRaises(AsdkApiException):
            handler.handle_error()

    def test_handle_unauthorized_exception_local_mode(self):
        from aladdinsdk.common.error.handlers.api import APIExceptionHandler
        from aladdinsdk.config import user_settings

        with mock.patch.object(user_settings, 'get_run_mode', return_value=user_settings.CONF_RUN_MODE_LOCAL), \
             mock.patch.object(user_settings, 'get_user_password', return_value=None), \
             mock.patch.object(user_settings, 'get_api_auth_type', return_value=user_settings.CONF_API_AUTH_TYPE_BASIC_AUTH), \
             mock.patch('aladdinsdk.common.error.handlers.api.keyringutil') as mock_keyring:

            class FakeUnauthorized(Exception):
                pass

            FakeUnauthorized.__module__ = "aladdinsdk.api.codegen.test.UnauthorizedException"
            FakeUnauthorized.__name__ = "UnauthorizedException"

            exc_obj = FakeUnauthorized("unauthorized")
            exc_obj.__class__ = FakeUnauthorized

            handler = APIExceptionHandler(exc_obj)
            handler.handle_error()
            mock_keyring.delete_user_password.assert_called_once()


class TestAsdkErrors(TestCase):
    def test_adc_exception_default_message(self):
        exc = AsdkAdcException()
        self.assertEqual(exc.message, "ADC Wrapper Exception")

    def test_adc_exception_custom_message(self):
        exc = AsdkAdcException("custom")
        self.assertEqual(exc.message, "custom")
