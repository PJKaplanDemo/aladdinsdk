from unittest import TestCase, mock
import os
from test.resources.testutils import utils


class TestInternalExceptionHandler(TestCase):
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
