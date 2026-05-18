"""
Copyright 2024 BlackRock, Inc.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
"""


class AsdkSetupException(Exception):
    """
    Raised for any invalid setup action performed, such as
    registering an incompatible handler class or providing an invalid configuration.
    """

    def __init__(self, message="ASDK Setup Exception", *args: object):
        self.message = message
        super().__init__(self.message, *args)


class AsdkApiException(Exception):
    """
    Raised by AladdinSDK's internal API wrapper when an API call
    encounters an unrecoverable error.
    """

    def __init__(self, message="API Wrapper Exception", *args: object) -> None:
        self.message = message
        super().__init__(self.message, *args)


class AsdkAdcException(Exception):
    """
    Raised by AladdinSDK's internal ADC (Aladdin Data Cloud) wrapper
    when a data cloud operation fails.
    """

    def __init__(self, message="ADC Wrapper Exception", *args: object) -> None:
        self.message = message
        super().__init__(self.message, *args)


class AsdkExportDataException(Exception):
    """
    Raised when an error occurs during data export operations,
    such as writing query results to a file or external storage.
    """

    def __init__(self, message="Export Data Exception", *args: object) -> None:
        self.message = message
        super().__init__(self.message, *args)


class AsdkEmailNotificationException(Exception):
    """
    Raised when the SDK fails to send an email notification,
    for example due to missing SMTP configuration or delivery failure.
    """

    def __init__(self, message="Email Notification Exception", *args: object) -> None:
        self.message = message
        super().__init__(self.message, *args)


class AsdkTransformationException(Exception):
    """
    Raised when a data transformation fails, such as converting
    a string to JSON, or a JSON response to a pandas DataFrame.
    """

    def __init__(self, message="", *args: object) -> None:
        self.message = message
        super().__init__(self.message, *args)


class AsdkOAuthException(Exception):
    """
    Raised when the OAuth token endpoint returns a failed response,
    such as invalid credentials or an expired refresh token.
    """

    def __init__(self, message="OAuth Token exception", *args: object) -> None:
        self.message = message
        super().__init__(self.message, *args)


class AsdkStorageException(Exception):
    """
    Raised when a storage operation fails, such as an S3 upload,
    download, or permission error.
    """

    def __init__(self, message="Storage exception", *args: object) -> None:
        self.message = message
        super().__init__(self.message, *args)