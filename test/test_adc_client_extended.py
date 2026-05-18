"""
Extended tests for aladdinsdk/adc/client.py

Covers edge cases and scenarios not exercised by the existing test_adc.py:
- Snowflake connector: close_connection (active/inactive), reconnect, get_connection regeneration
- query_sql and write_frame with custom parameters
- use_* methods with None values (no-op guards)
- update_domain_sdk_query_tag_suffix boundary cases (empty, too long, valid)
- _validate_identifier edge cases (starts with digit, special chars)
- _get_sqlalchemy_engine via query_sql with connector type
"""

from unittest import TestCase, mock
from unittest.mock import MagicMock, Mock, PropertyMock
import os
import importlib

from test.resources.testutils import utils, extmocks
import pandas as pd
import pandas.testing as pandastesting


class TestADCClientConnectorCloseAndReconnect(TestCase):
    """Tests for close_connection and reconnect using snowflake-connector-python."""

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

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_close_active_connection_connector(self, requests_mock, api_patch, sfc_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.close.return_value = None
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        self.assertIsNotNone(client.get_connection())
        result = client.close_connection()
        mock_conn.close.assert_called_once()

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_close_inactive_connection_connector(self, requests_mock, api_patch, sfc_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = True
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        result = client.close_connection()
        self.assertFalse(result)

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_reconnect_active_connection_connector(self, requests_mock, api_patch, sfc_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.reconnect()
        mock_conn.close.assert_called_once()
        # connect called twice: once in __init__, once in reconnect
        self.assertEqual(sfc_mock.call_count, 2)

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_reconnect_inactive_connection_connector(self, requests_mock, api_patch, sfc_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = True
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.reconnect()
        # close should NOT be called since connection is already inactive
        mock_conn.close.assert_not_called()
        # connect called twice: once in __init__, once in reconnect
        self.assertEqual(sfc_mock.call_count, 2)

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_get_connection_regenerates_when_inactive_connector(self, requests_mock, api_patch, sfc_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        # First get_connection returns existing active connection
        conn1 = client.get_connection()
        self.assertEqual(sfc_mock.call_count, 1)

        # Now simulate connection becoming inactive
        mock_conn.is_closed.return_value = True
        conn2 = client.get_connection()
        # Should have called connect again to regenerate
        self.assertEqual(sfc_mock.call_count, 2)


class TestADCClientUseMethodsNoneGuard(TestCase):
    """Tests that use_* methods are no-ops when None is passed."""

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

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_use_warehouse_none_is_noop(self, generate_conn_mock):
        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        original_warehouse = client._warehouse
        client.use_warehouse(None)
        self.assertEqual(client._warehouse, original_warehouse)

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_use_role_none_is_noop(self, generate_conn_mock):
        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        original_role = client._role
        client.use_role(None)
        self.assertEqual(client._role, original_role)

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_use_database_none_is_noop(self, generate_conn_mock):
        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        original_db = client._database
        client.use_database(None)
        self.assertEqual(client._database, original_db)

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_use_schema_none_is_noop(self, generate_conn_mock):
        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        original_schema = client._schema
        client.use_schema(None)
        self.assertEqual(client._schema, original_schema)


class TestQueryTagSuffixEdgeCases(TestCase):
    """Tests for update_domain_sdk_query_tag_suffix boundary conditions."""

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

    def test_query_tag_suffix_too_long(self):
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException
        from aladdinsdk.adc.client import update_domain_sdk_query_tag_suffix
        with self.assertRaises(AsdkAdcException):
            update_domain_sdk_query_tag_suffix("a" * 16)

    def test_query_tag_suffix_empty_string(self):
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException
        from aladdinsdk.adc.client import update_domain_sdk_query_tag_suffix
        with self.assertRaises(AsdkAdcException):
            update_domain_sdk_query_tag_suffix("")

    def test_query_tag_suffix_valid_max_length(self):
        from aladdinsdk.adc.client import update_domain_sdk_query_tag_suffix, _ASDK_QUERY_TAG_PATTERN, _DEFAULT_SDK_QUERY_TAG_SUFFIX
        valid_suffix = "a" * 15
        update_domain_sdk_query_tag_suffix(valid_suffix)
        # Verify suffix was applied by checking it via a new client
        import aladdinsdk.adc.client as adc_mod
        self.assertEqual(adc_mod._DEFAULT_SDK_QUERY_TAG_SUFFIX, valid_suffix)
        # Reset for other tests
        update_domain_sdk_query_tag_suffix("Core")

    def test_query_tag_suffix_with_dots_and_slashes(self):
        from aladdinsdk.adc.client import update_domain_sdk_query_tag_suffix
        import aladdinsdk.adc.client as adc_mod
        update_domain_sdk_query_tag_suffix("sdk.v1/test")
        self.assertEqual(adc_mod._DEFAULT_SDK_QUERY_TAG_SUFFIX, "sdk.v1/test")
        # Reset
        update_domain_sdk_query_tag_suffix("Core")


class TestValidateIdentifierEdgeCases(TestCase):
    """Tests for _validate_identifier edge cases."""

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

    def test_identifier_starting_with_digit_rejected(self):
        from aladdinsdk.adc.client import _validate_identifier
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException
        with self.assertRaises(AsdkAdcException):
            _validate_identifier("1WAREHOUSE", "warehouse")

    def test_identifier_with_spaces_rejected(self):
        from aladdinsdk.adc.client import _validate_identifier
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException
        with self.assertRaises(AsdkAdcException):
            _validate_identifier("MY WAREHOUSE", "warehouse")

    def test_identifier_with_dash_rejected(self):
        from aladdinsdk.adc.client import _validate_identifier
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException
        with self.assertRaises(AsdkAdcException):
            _validate_identifier("my-warehouse", "warehouse")

    def test_identifier_with_underscore_accepted(self):
        from aladdinsdk.adc.client import _validate_identifier
        _validate_identifier("_PRIVATE_WH", "warehouse")

    def test_identifier_with_dollar_sign_accepted(self):
        from aladdinsdk.adc.client import _validate_identifier
        _validate_identifier("WH$1", "warehouse")


class TestQuerySqlWithCustomParams(TestCase):
    """Tests for query_sql with various optional parameters."""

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

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('snowflake.connector.connect')
    @mock.patch('pandas.read_sql')
    def test_query_sql_with_index_col_and_params(self, pandas_read_sql_mock, sfc_mock, api_patch, requests_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        mock_df = pd.DataFrame({'id': [1, 2], 'name': ['a', 'b']})
        pandas_read_sql_mock.return_value = mock_df

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        mock_engine = MagicMock()
        with mock.patch.object(aladdinsdk.adc.client, 'create_engine', return_value=mock_engine):
            client = ADCClient()
            result = client.query_sql(
                'SELECT * FROM test_table WHERE id = %(id)s',
                index_col=['id'],
                coerce_float=False,
                params={'id': 1},
                columns=['id', 'name']
            )
            pandastesting.assert_frame_equal(result, mock_df)
            pandas_read_sql_mock.assert_called_once_with(
                sql='SELECT * FROM test_table WHERE id = %(id)s',
                con=mock_engine,
                index_col=['id'],
                coerce_float=False,
                params={'id': 1},
                parse_dates=None,
                columns=['id', 'name'],
                chunksize=None
            )

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    def test_query_sql_snowpark_returns_pandas(self, sf_session_mock, sf_session_builder_mock, api_patch, requests_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        expected_df = pd.DataFrame({'col_a': [1, 2], 'col_b': ['x', 'y']})

        mock_snowpark = MagicMock()
        mock_snowpark._conn = MagicMock()
        mock_snowpark._conn.is_closed.return_value = False
        mock_sql_result = MagicMock()
        mock_sql_result.toPandas.return_value = expected_df
        mock_snowpark.sql.return_value = mock_sql_result
        sf_session_mock.return_value = mock_snowpark

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(connection_type="snowflake-snowpark-python")
        result = client.query_sql('SELECT col_a, col_b FROM test_table')
        pandastesting.assert_frame_equal(result, expected_df)
        mock_snowpark.sql.assert_called_once_with('SELECT col_a, col_b FROM test_table')


class TestWriteFrameWithCustomParams(TestCase):
    """Tests for write_frame with custom parameters."""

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

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('snowflake.connector.connect')
    @mock.patch('snowflake.connector.pandas_tools.write_pandas')
    def test_write_frame_with_custom_params_connector(self, sfc_write_mock, sfc_mock, api_patch, requests_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        mock_df = pd.DataFrame({'col1': [1, 2, 3]})
        sfc_write_mock.return_value = True, 1, 3, mock_df

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        is_success, chunks, rows = client.write_frame(
            mock_df, "MY_TABLE",
            database="TEST_DB",
            schema="TEST_SCHEMA",
            chunk_size=1000,
            compression="snappy",
            on_error="continue",
            parallel=8,
            quote_identifiers=False,
            auto_create_table=True,
            overwrite=True,
            table_type="transient"
        )

        self.assertTrue(is_success)
        self.assertEqual(rows, 3)
        sfc_write_mock.assert_called_once_with(
            conn=mock_conn,
            df=mock_df,
            table_name="MY_TABLE",
            database="TEST_DB",
            schema="TEST_SCHEMA",
            chunk_size=1000,
            compression="snappy",
            on_error="continue",
            parallel=8,
            quote_identifiers=False,
            auto_create_table=True,
            overwrite=True,
            table_type="transient"
        )

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    def test_write_frame_snowpark_with_custom_params(self, sf_session_mock, sf_session_builder_mock, api_patch, requests_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_snowpark = MagicMock()
        mock_snowpark._conn = MagicMock()
        mock_snowpark._conn.is_closed.return_value = False

        mock_table = MagicMock()
        mock_snowpark.write_pandas.return_value = mock_table
        sf_session_mock.return_value = mock_snowpark

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        mock_df = pd.DataFrame({'col1': [10, 20]})
        client = ADCClient(connection_type="snowflake-snowpark-python")
        result = client.write_frame(
            mock_df, "MY_TABLE",
            database="TEST_DB",
            schema="TEST_SCHEMA",
            auto_create_table=True,
            overwrite=True
        )

        self.assertIsNotNone(result)
        mock_snowpark.write_pandas.assert_called_once_with(
            df=mock_df,
            table_name="MY_TABLE",
            database="TEST_DB",
            schema="TEST_SCHEMA",
            chunk_size=None,
            compression="gzip",
            on_error="abort_statement",
            parallel=4,
            quote_identifiers=True,
            auto_create_table=True,
            overwrite=True,
            table_type=""
        )


class TestADCClientConnectionNone(TestCase):
    """Tests for edge cases when _connection is None."""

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

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_close_connection_when_none(self, generate_conn_mock):
        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        result = client.close_connection()
        self.assertFalse(result)

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_get_connection_regenerates_when_none(self, generate_conn_mock):
        generate_conn_mock.return_value = None
        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        # Set connection to None to simulate lost connection
        client._connection = None
        mock_new_conn = MagicMock()
        mock_new_conn.is_closed.return_value = False
        generate_conn_mock.return_value = mock_new_conn
        conn = client.get_connection()
        self.assertEqual(conn, mock_new_conn)


class TestADCClientExecuteWithCursor(TestCase):
    """Tests for _execute_with_cursor for both connector types."""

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

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_execute_with_cursor_connector(self, requests_mock, api_patch, sfc_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.use_warehouse("NEW_WH")
        mock_cursor.execute.assert_called_with("USE WAREHOUSE NEW_WH")
        self.assertEqual(client._warehouse, "NEW_WH")

        client.use_role("NEW_ROLE")
        mock_cursor.execute.assert_called_with("USE ROLE NEW_ROLE")
        self.assertEqual(client._role, "NEW_ROLE")

        client.use_database("NEW_DB")
        mock_cursor.execute.assert_called_with("USE DATABASE NEW_DB")
        self.assertEqual(client._database, "NEW_DB")

        client.use_schema("NEW_SCHEMA")
        mock_cursor.execute.assert_called_with("USE SCHEMA NEW_SCHEMA")
        self.assertEqual(client._schema, "NEW_SCHEMA")

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    def test_execute_with_cursor_snowpark(self, api_patch, sf_session_mock, sf_session_builder_mock, requests_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_snowpark = MagicMock()
        mock_snowpark._conn = MagicMock()
        mock_snowpark._conn.is_closed.return_value = False
        mock_cursor = MagicMock()
        mock_snowpark._conn._cursor = mock_cursor
        sf_session_mock.return_value = mock_snowpark

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(connection_type="snowflake-snowpark-python")
        client.use_warehouse("SNOWPARK_WH")
        mock_cursor.execute.assert_called_with("USE WAREHOUSE SNOWPARK_WH")
        self.assertEqual(client._warehouse, "SNOWPARK_WH")


class TestGetSqlAlchemyEngine(TestCase):
    """Tests for _get_sqlalchemy_engine."""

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

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_get_sqlalchemy_engine_uses_creator(self, requests_mock, api_patch, sfc_mock):
        token_response = MagicMock()
        token_response.access_token = "testtoken"
        mock_api = MagicMock()
        mock_api.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        mock_engine = MagicMock()
        with mock.patch.object(aladdinsdk.adc.client, 'create_engine', return_value=mock_engine) as create_engine_mock:
            client = ADCClient()
            engine = client._get_sqlalchemy_engine()
            self.assertEqual(engine, mock_engine)
            create_engine_mock.assert_called_once()
            # Verify the creator arg was passed
            call_kwargs = create_engine_mock.call_args
            self.assertEqual(call_kwargs[0][0], 'snowflake://')
            self.assertIn('creator', call_kwargs[1])
