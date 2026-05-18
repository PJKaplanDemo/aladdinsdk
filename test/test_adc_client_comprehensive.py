"""
Comprehensive unit tests for aladdinsdk/adc/client.py (ADCClient class).
These tests focus on edge cases, error handling, and isolated unit testing
of individual methods using lightweight mocking.
"""

from unittest import TestCase, mock
from unittest.mock import MagicMock, Mock, patch, PropertyMock
import os
import importlib

from test.resources.testutils import utils, extmocks
import pandas as pd
import pandas.testing as pandastesting


class TestADCClientConnectionEstablishment(TestCase):
    """Tests for ADCClient connection establishment with both connector types."""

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
    def test_snowflake_connector_connection_creates_connection(self, requests_mock, api_patch, sfc_mock):
        """Test that snowflake connector type creates connection via snowflake.connector.connect."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        self.assertIsNotNone(client._connection)
        sfc_mock.assert_called_once()

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    def test_snowpark_connection_creates_session(self, api_patch, sf_session_mock, sf_session_builder_mock, requests_mock):
        """Test that snowpark type creates connection via Session.builder."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_session = MagicMock()
        mock_session._conn.is_closed.return_value = False
        sf_session_mock.return_value = mock_session

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(connection_type="snowflake-snowpark-python")
        self.assertIsNotNone(client._connection)

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_invalid_connection_type_raises_exception(self, requests_mock):
        """Test that an invalid connection type raises AsdkAdcException."""
        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        with self.assertRaises(AsdkAdcException):
            ADCClient(connection_type="invalid-type")

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_default_session_params_empty_when_none_provided(self, gen_conn_mock):
        """Test default session parameters only contain QUERY_TAG."""
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        self.assertIn('QUERY_TAG', client._session_parameters)
        self.assertEqual(len(client._session_parameters), 1)

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_custom_session_params_preserved(self, gen_conn_mock):
        """Test that custom session parameters are preserved alongside QUERY_TAG."""
        from aladdinsdk.adc.client import ADCClient

        custom_params = {'TIMEZONE': 'UTC', 'LOCK_TIMEOUT': '3600'}
        client = ADCClient(session_parameters=custom_params)
        self.assertEqual(client._session_parameters['TIMEZONE'], 'UTC')
        self.assertEqual(client._session_parameters['LOCK_TIMEOUT'], '3600')
        self.assertIn('QUERY_TAG', client._session_parameters)

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_custom_query_tag_appended_to_sdk_tag(self, gen_conn_mock):
        """Test that user-provided QUERY_TAG is appended to the SDK query tag."""
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(session_parameters={'QUERY_TAG': 'MyCustomTag'})
        self.assertTrue(client._session_parameters['QUERY_TAG'].startswith('QueryViaSDK-AladdinSDK-'))
        self.assertIn('MyCustomTag', client._session_parameters['QUERY_TAG'])

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_init_stores_connection_params(self, gen_conn_mock):
        """Test that init stores all connection parameters."""
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(
            account='test_account',
            role='test_role',
            warehouse='test_wh',
            database='test_db',
            schema='test_schema'
        )
        self.assertEqual(client._account, 'test_account')
        self.assertEqual(client._role, 'test_role')
        self.assertEqual(client._warehouse, 'test_wh')
        self.assertEqual(client._database, 'test_db')
        self.assertEqual(client._schema, 'test_schema')


class TestADCClientQuerySQL(TestCase):
    """Tests for the query_sql method."""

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
    def test_query_sql_connector_returns_dataframe(self, pd_read_sql_mock, sfc_mock, api_patch, requests_mock):
        """Test query_sql with connector type returns a DataFrame."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        expected_df = pd.DataFrame({'col1': [1, 2, 3], 'col2': ['a', 'b', 'c']})
        pd_read_sql_mock.return_value = expected_df

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        mock_engine = MagicMock()
        with mock.patch.object(aladdinsdk.adc.client, 'create_engine', return_value=mock_engine):
            client = ADCClient()
            result = client.query_sql('SELECT * FROM test_table')
            pandastesting.assert_frame_equal(result, expected_df)

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('snowflake.connector.connect')
    @mock.patch('pandas.read_sql')
    def test_query_sql_connector_passes_all_params(self, pd_read_sql_mock, sfc_mock, api_patch, requests_mock):
        """Test query_sql passes index_col, coerce_float, params, parse_dates, columns, chunksize."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        expected_df = pd.DataFrame({'col1': [1]})
        pd_read_sql_mock.return_value = expected_df

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        mock_engine = MagicMock()
        with mock.patch.object(aladdinsdk.adc.client, 'create_engine', return_value=mock_engine):
            client = ADCClient()
            result = client.query_sql(
                'SELECT col1 FROM test_table',
                index_col=['col1'],
                coerce_float=False,
                params={'name': 'value'},
                parse_dates=['date_col'],
                columns=['col1'],
                chunksize=100
            )

            pd_read_sql_mock.assert_called_once_with(
                sql='SELECT col1 FROM test_table',
                con=mock_engine,
                index_col=['col1'],
                coerce_float=False,
                params={'name': 'value'},
                parse_dates=['date_col'],
                columns=['col1'],
                chunksize=100
            )

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('snowflake.connector.connect')
    @mock.patch('pandas.read_sql')
    def test_query_sql_connector_error_raises_exception(self, pd_read_sql_mock, sfc_mock, api_patch, requests_mock):
        """Test query_sql raises exception on database error."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        pd_read_sql_mock.side_effect = Exception("Database connection failed")

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        mock_engine = MagicMock()
        with mock.patch.object(aladdinsdk.adc.client, 'create_engine', return_value=mock_engine):
            client = ADCClient()
            with self.assertRaises(Exception) as ctx:
                client.query_sql('SELECT * FROM nonexistent_table')
            self.assertIn("Database connection failed", str(ctx.exception))

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    def test_query_sql_snowpark_returns_dataframe(self, api_patch, sf_session_mock, sf_session_builder_mock, requests_mock):
        """Test query_sql with snowpark type returns a DataFrame via conn.sql().toPandas()."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        expected_df = pd.DataFrame({'col_a': [1, 2], 'col_b': ['x', 'y']})

        mock_session = MagicMock()
        mock_session._conn.is_closed.return_value = False
        mock_snowpark_df = MagicMock()
        mock_snowpark_df.toPandas.return_value = expected_df
        mock_session.sql.return_value = mock_snowpark_df
        sf_session_mock.return_value = mock_session

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(connection_type="snowflake-snowpark-python")
        result = client.query_sql('SELECT col_a, col_b FROM test_table')

        pandastesting.assert_frame_equal(result, expected_df)
        mock_session.sql.assert_called_once_with('SELECT col_a, col_b FROM test_table')

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    def test_query_sql_snowpark_error_raises_exception(self, api_patch, sf_session_mock, sf_session_builder_mock, requests_mock):
        """Test query_sql with snowpark type raises exception on error."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_session = MagicMock()
        mock_session._conn.is_closed.return_value = False
        mock_session.sql.side_effect = Exception("SQL execution failed")
        sf_session_mock.return_value = mock_session

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(connection_type="snowflake-snowpark-python")
        with self.assertRaises(Exception) as ctx:
            client.query_sql('INVALID SQL')
        self.assertIn("SQL execution failed", str(ctx.exception))


class TestADCClientWriteFrame(TestCase):
    """Tests for the write_frame method."""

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
    def test_write_frame_connector_success(self, write_pandas_mock, sfc_mock, api_patch, requests_mock):
        """Test write_frame with connector type returns success tuple."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        write_pandas_mock.return_value = (True, 2, 100, MagicMock())

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        df = pd.DataFrame({'A': [1, 2, 3]})
        is_success, chunks, rows = client.write_frame(df, "TEST_TABLE")

        self.assertTrue(is_success)
        self.assertEqual(chunks, 2)
        self.assertEqual(rows, 100)

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('snowflake.connector.connect')
    @mock.patch('snowflake.connector.pandas_tools.write_pandas')
    def test_write_frame_connector_with_all_params(self, write_pandas_mock, sfc_mock, api_patch, requests_mock):
        """Test write_frame passes all parameters correctly."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        write_pandas_mock.return_value = (True, 1, 50, MagicMock())

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        df = pd.DataFrame({'B': [4, 5, 6]})
        client.write_frame(
            df,
            "CUSTOM_TABLE",
            database="MY_DB",
            schema="MY_SCHEMA",
            chunk_size=500,
            compression="snappy",
            on_error="continue",
            parallel=8,
            quote_identifiers=False,
            auto_create_table=True,
            overwrite=True,
            table_type="temp"
        )

        write_pandas_mock.assert_called_once_with(
            conn=mock_conn,
            df=df,
            table_name="CUSTOM_TABLE",
            database="MY_DB",
            schema="MY_SCHEMA",
            chunk_size=500,
            compression="snappy",
            on_error="continue",
            parallel=8,
            quote_identifiers=False,
            auto_create_table=True,
            overwrite=True,
            table_type="temp"
        )

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('snowflake.connector.connect')
    @mock.patch('snowflake.connector.pandas_tools.write_pandas')
    def test_write_frame_connector_error_raises_exception(self, write_pandas_mock, sfc_mock, api_patch, requests_mock):
        """Test write_frame raises exception on write error."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        write_pandas_mock.side_effect = Exception("Write operation failed")

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        df = pd.DataFrame({'A': [1]})
        with self.assertRaises(Exception) as ctx:
            client.write_frame(df, "FAIL_TABLE")
        self.assertIn("Write operation failed", str(ctx.exception))

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    def test_write_frame_snowpark_success(self, api_patch, sf_session_mock, sf_session_builder_mock, requests_mock):
        """Test write_frame with snowpark type calls conn.write_pandas."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_session = MagicMock()
        mock_session._conn.is_closed.return_value = False
        mock_table = MagicMock()
        mock_session.write_pandas.return_value = mock_table
        sf_session_mock.return_value = mock_session

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(connection_type="snowflake-snowpark-python")
        df = pd.DataFrame({'X': [10, 20]})
        result = client.write_frame(df, "SP_TABLE")

        self.assertEqual(result, mock_table)
        mock_session.write_pandas.assert_called_once()

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    def test_write_frame_snowpark_error_raises_exception(self, api_patch, sf_session_mock, sf_session_builder_mock, requests_mock):
        """Test write_frame with snowpark type raises exception on error."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_session = MagicMock()
        mock_session._conn.is_closed.return_value = False
        mock_session.write_pandas.side_effect = Exception("Snowpark write failed")
        sf_session_mock.return_value = mock_session

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(connection_type="snowflake-snowpark-python")
        df = pd.DataFrame({'Y': [5]})
        with self.assertRaises(Exception) as ctx:
            client.write_frame(df, "FAIL_TABLE")
        self.assertIn("Snowpark write failed", str(ctx.exception))


class TestADCClientConnectionManagement(TestCase):
    """Tests for connection management: get_connection, close_connection, reconnect."""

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
    def test_get_connection_returns_active_connection(self, requests_mock, api_patch, sfc_mock):
        """Test get_connection returns existing active connection without reconnecting."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        conn1 = client.get_connection()
        conn2 = client.get_connection()
        self.assertEqual(conn1, conn2)
        # Only called once during init
        sfc_mock.assert_called_once()

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_get_connection_reconnects_when_closed(self, requests_mock, api_patch, sfc_mock):
        """Test get_connection creates new connection when existing one is closed."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        # Simulate connection becoming closed
        mock_conn.is_closed.return_value = True

        new_mock_conn = MagicMock()
        new_mock_conn.is_closed.return_value = False
        sfc_mock.return_value = new_mock_conn

        result = client.get_connection()
        self.assertEqual(result, new_mock_conn)
        # Called twice: once during init, once during reconnect
        self.assertEqual(sfc_mock.call_count, 2)

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_close_connection_connector_active(self, requests_mock, api_patch, sfc_mock):
        """Test close_connection closes active snowflake connector connection."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_conn.close.return_value = None
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.close_connection()
        mock_conn.close.assert_called_once()

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_close_connection_connector_inactive_returns_false(self, requests_mock, api_patch, sfc_mock):
        """Test close_connection returns False when connection is already closed."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        # Simulate connection is now closed
        mock_conn.is_closed.return_value = True

        result = client.close_connection()
        self.assertFalse(result)

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_reconnect_connector_closes_and_recreates(self, requests_mock, api_patch, sfc_mock):
        """Test reconnect closes active connection and creates new one."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.reconnect()

        mock_conn.close.assert_called_once()
        # connect called twice: init + reconnect
        self.assertEqual(sfc_mock.call_count, 2)

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_reconnect_connector_inactive_skips_close(self, requests_mock, api_patch, sfc_mock):
        """Test reconnect skips close when connection is already inactive."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        # Simulate connection became inactive
        mock_conn.is_closed.return_value = True

        client.reconnect()
        # close should not have been called since connection is inactive
        mock_conn.close.assert_not_called()
        # Still reconnects
        self.assertEqual(sfc_mock.call_count, 2)

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_get_connection_with_none_connection_reconnects(self, requests_mock, api_patch, sfc_mock):
        """Test get_connection reconnects when _connection is None."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        # Force connection to None
        client._connection = None

        new_conn = MagicMock()
        new_conn.is_closed.return_value = False
        sfc_mock.return_value = new_conn

        result = client.get_connection()
        self.assertEqual(result, new_conn)


class TestADCClientUseCommands(TestCase):
    """Tests for use_warehouse, use_role, use_database, use_schema methods."""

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

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_use_warehouse_with_none_does_nothing(self, gen_conn_mock):
        """Test use_warehouse with None does not execute SQL."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        gen_conn_mock.return_value = mock_conn

        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        client.use_warehouse(None)
        mock_conn.cursor.assert_not_called()

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_use_role_with_none_does_nothing(self, gen_conn_mock):
        """Test use_role with None does not execute SQL."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        gen_conn_mock.return_value = mock_conn

        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        client.use_role(None)
        mock_conn.cursor.assert_not_called()

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_use_database_with_none_does_nothing(self, gen_conn_mock):
        """Test use_database with None does not execute SQL."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        gen_conn_mock.return_value = mock_conn

        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        client.use_database(None)
        mock_conn.cursor.assert_not_called()

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_use_schema_with_none_does_nothing(self, gen_conn_mock):
        """Test use_schema with None does not execute SQL."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        gen_conn_mock.return_value = mock_conn

        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        client.use_schema(None)
        mock_conn.cursor.assert_not_called()

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_use_warehouse_updates_internal_state(self, requests_mock, api_patch, sfc_mock):
        """Test use_warehouse updates self._warehouse."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.use_warehouse("NEW_WH")
        self.assertEqual(client._warehouse, "NEW_WH")

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_use_role_updates_internal_state(self, requests_mock, api_patch, sfc_mock):
        """Test use_role updates self._role."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.use_role("ADMIN")
        self.assertEqual(client._role, "ADMIN")

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_use_database_updates_internal_state(self, requests_mock, api_patch, sfc_mock):
        """Test use_database updates self._database."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.use_database("NEW_DB")
        self.assertEqual(client._database, "NEW_DB")

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_use_schema_updates_internal_state(self, requests_mock, api_patch, sfc_mock):
        """Test use_schema updates self._schema."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.use_schema("NEW_SCHEMA")
        self.assertEqual(client._schema, "NEW_SCHEMA")

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_use_warehouse_rejects_sql_injection(self, gen_conn_mock):
        """Test use_warehouse rejects identifiers with SQL injection attempts."""
        from aladdinsdk.adc.client import ADCClient
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        client = ADCClient()
        for invalid in ["WH; DROP TABLE x", "1INVALID", "SPACE HERE", ""]:
            if invalid == "":
                continue
            with self.assertRaises(AsdkAdcException):
                client.use_warehouse(invalid)

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_use_role_rejects_sql_injection(self, gen_conn_mock):
        """Test use_role rejects identifiers with special characters."""
        from aladdinsdk.adc.client import ADCClient
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        client = ADCClient()
        with self.assertRaises(AsdkAdcException):
            client.use_role("ROLE;--")

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_use_database_rejects_sql_injection(self, gen_conn_mock):
        """Test use_database rejects identifiers with special characters."""
        from aladdinsdk.adc.client import ADCClient
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        client = ADCClient()
        with self.assertRaises(AsdkAdcException):
            client.use_database("DB' OR '1'='1")

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_use_schema_rejects_sql_injection(self, gen_conn_mock):
        """Test use_schema rejects identifiers with special characters."""
        from aladdinsdk.adc.client import ADCClient
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        client = ADCClient()
        with self.assertRaises(AsdkAdcException):
            client.use_schema("SCHEMA\nDROP TABLE")

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_valid_identifiers_with_dollar_sign(self, gen_conn_mock):
        """Test that identifiers with dollar signs are accepted."""
        from aladdinsdk.adc.client import _validate_identifier
        _validate_identifier("TABLE$1", "test")
        _validate_identifier("_private_var", "test")
        _validate_identifier("A", "test")

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None)
    def test_identifiers_starting_with_number_rejected(self, gen_conn_mock):
        """Test that identifiers starting with a number are rejected."""
        from aladdinsdk.adc.client import _validate_identifier
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        with self.assertRaises(AsdkAdcException):
            _validate_identifier("1TABLE", "test")


class TestADCClientGetSQLAlchemyEngine(TestCase):
    """Tests for the _get_sqlalchemy_engine method."""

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
    def test_get_sqlalchemy_engine_creates_engine(self, requests_mock, api_patch, sfc_mock):
        """Test _get_sqlalchemy_engine creates a SQLAlchemy engine with snowflake:// URL."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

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
            call_args = create_engine_mock.call_args
            self.assertEqual(call_args[0][0], 'snowflake://')
            self.assertIn('creator', call_args[1])

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_get_sqlalchemy_engine_creator_uses_get_connection(self, requests_mock, api_patch, sfc_mock):
        """Test that the creator lambda in _get_sqlalchemy_engine calls get_connection."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        captured_creator = None

        def capture_create_engine(*args, **kwargs):
            nonlocal captured_creator
            captured_creator = kwargs.get('creator')
            return MagicMock()

        with mock.patch.object(aladdinsdk.adc.client, 'create_engine', side_effect=capture_create_engine):
            client = ADCClient()
            client._get_sqlalchemy_engine()

            # Call the creator lambda and verify it returns the connection
            result = captured_creator()
            self.assertEqual(result, mock_conn)


class TestADCClientExecuteWithCursor(TestCase):
    """Tests for the _execute_with_cursor method."""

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
    def test_execute_with_cursor_connector_type(self, requests_mock, api_patch, sfc_mock):
        """Test _execute_with_cursor uses cursor().execute() for connector type."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client._execute_with_cursor("USE WAREHOUSE TEST_WH")
        mock_cursor.execute.assert_called_once_with("USE WAREHOUSE TEST_WH")

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    def test_execute_with_cursor_snowpark_type(self, api_patch, sf_session_mock, sf_session_builder_mock, requests_mock):
        """Test _execute_with_cursor uses _conn._cursor.execute() for snowpark type."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_session = MagicMock()
        mock_session._conn.is_closed.return_value = False
        mock_cursor = MagicMock()
        mock_session._conn._cursor = mock_cursor
        sf_session_mock.return_value = mock_session

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(connection_type="snowflake-snowpark-python")
        client._execute_with_cursor("USE ROLE ANALYST")
        mock_cursor.execute.assert_called_once_with("USE ROLE ANALYST")


class TestADCClientIsConnectionActive(TestCase):
    """Tests for the _is_connection_active method."""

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

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_is_connection_active_connector_true(self, gen_conn_mock):
        """Test _is_connection_active returns True for active connector connection."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        gen_conn_mock.return_value = mock_conn

        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        self.assertTrue(client._is_connection_active())

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_is_connection_active_connector_false_when_closed(self, gen_conn_mock):
        """Test _is_connection_active returns False for closed connector connection."""
        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = True
        gen_conn_mock.return_value = mock_conn

        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        self.assertFalse(client._is_connection_active())

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_is_connection_active_connector_false_when_none(self, gen_conn_mock):
        """Test _is_connection_active returns False when connection is None."""
        gen_conn_mock.return_value = None

        from aladdinsdk.adc.client import ADCClient
        client = ADCClient()
        self.assertFalse(client._is_connection_active())

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_is_connection_active_snowpark_true(self, gen_conn_mock):
        """Test _is_connection_active returns True for active snowpark session."""
        mock_session = MagicMock()
        mock_session._conn.is_closed.return_value = False
        gen_conn_mock.return_value = mock_session

        from aladdinsdk.adc.client import ADCClient
        client = ADCClient(connection_type="snowflake-snowpark-python")
        self.assertTrue(client._is_connection_active())

    @mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection")
    def test_is_connection_active_snowpark_false_when_closed(self, gen_conn_mock):
        """Test _is_connection_active returns False for closed snowpark session."""
        mock_session = MagicMock()
        mock_session._conn.is_closed.return_value = True
        gen_conn_mock.return_value = mock_session

        from aladdinsdk.adc.client import ADCClient
        client = ADCClient(connection_type="snowflake-snowpark-python")
        self.assertFalse(client._is_connection_active())


class TestUpdateDomainSDKQueryTagSuffix(TestCase):
    """Tests for the update_domain_sdk_query_tag_suffix function."""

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

    def test_valid_suffix_updates_tag(self):
        """Test that a valid alphanumeric suffix updates the global tag."""
        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import update_domain_sdk_query_tag_suffix, _DEFAULT_SDK_QUERY_TAG_SUFFIX

        update_domain_sdk_query_tag_suffix("MyDomain")
        # Verify by creating a client and checking the tag
        with mock.patch("aladdinsdk.adc.client.ADCClient._generate_adc_connection", return_value=None):
            from aladdinsdk.adc.client import ADCClient
            client = ADCClient()
            self.assertIn("MyDomain", client._session_parameters['QUERY_TAG'])

    def test_suffix_with_dots_and_slashes_accepted(self):
        """Test that suffixes with dots and slashes are accepted."""
        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import update_domain_sdk_query_tag_suffix

        update_domain_sdk_query_tag_suffix("v1.0/test")

    def test_suffix_too_long_raises_exception(self):
        """Test that suffix longer than 15 chars raises AsdkAdcException."""
        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import update_domain_sdk_query_tag_suffix
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        with self.assertRaises(AsdkAdcException):
            update_domain_sdk_query_tag_suffix("ThisIsWayTooLongForASuffix")

    def test_suffix_with_special_chars_raises_exception(self):
        """Test that suffix with special characters raises AsdkAdcException."""
        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import update_domain_sdk_query_tag_suffix
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        with self.assertRaises(AsdkAdcException):
            update_domain_sdk_query_tag_suffix("bad@chars!")

    def test_empty_suffix_raises_exception(self):
        """Test that empty suffix raises AsdkAdcException."""
        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import update_domain_sdk_query_tag_suffix
        from aladdinsdk.common.error.asdkerrors import AsdkAdcException

        with self.assertRaises(AsdkAdcException):
            update_domain_sdk_query_tag_suffix("")


class TestADCClientGenerateConnection(TestCase):
    """Tests for _generate_adc_connection method."""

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
    def test_generate_connection_connector_calls_sf_connect(self, requests_mock, api_patch, sfc_mock):
        """Test _generate_adc_connection calls snowflake.connector.connect for connector type."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        self.assertEqual(client._connection, mock_conn)
        sfc_mock.assert_called_once()

    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    @mock.patch('snowflake.snowpark.Session.builder.configs')
    @mock.patch('snowflake.snowpark.Session.SessionBuilder.create')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    def test_generate_connection_snowpark_calls_session_builder(self, api_patch, sf_session_mock, sf_session_builder_mock, requests_mock):
        """Test _generate_adc_connection uses Session.builder for snowpark type."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_session = MagicMock()
        mock_session._conn.is_closed.return_value = False
        sf_session_mock.return_value = mock_session

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient(connection_type="snowflake-snowpark-python")
        self.assertEqual(client._connection, mock_session)


class TestADCClientCloseConnectionConnectorType(TestCase):
    """Additional close_connection tests specifically for connector type."""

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
    def test_close_connection_calls_close_on_active_connector(self, requests_mock, api_patch, sfc_mock):
        """Test close_connection properly calls close() on active snowflake connector."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        client.close_connection()
        mock_conn.close.assert_called_once()

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_close_non_active_connection_returns_false(self, requests_mock, api_patch, sfc_mock):
        """Test close_connection returns False when connector connection is not active."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        mock_conn.is_closed.return_value = True
        result = client.close_connection()
        self.assertFalse(result)


class TestADCClientReconnectConnectorType(TestCase):
    """Tests for reconnect method with snowflake connector type."""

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
    def test_reconnect_with_active_connector_closes_first(self, requests_mock, api_patch, sfc_mock):
        """Test reconnect closes active connection before creating new one."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        original_conn = client._connection
        client.reconnect()

        original_conn.close.assert_called_once()
        self.assertEqual(sfc_mock.call_count, 2)

    @mock.patch('snowflake.connector.connect')
    @mock.patch('aladdinsdk.common.authentication.adc.AladdinAPI')
    @mock.patch('requests.get', side_effect=extmocks.mocked_successful_requests_get)
    def test_reconnect_with_inactive_connector_skips_close(self, requests_mock, api_patch, sfc_mock):
        """Test reconnect does not call close when connector connection is inactive."""
        token_response = MagicMock()
        token_response.access_token = "test_token"
        mock_api_client = MagicMock()
        mock_api_client.call_api = Mock(return_value=token_response)
        api_patch.return_value = mock_api_client

        mock_conn = MagicMock()
        mock_conn.is_closed.return_value = False
        sfc_mock.return_value = mock_conn

        import aladdinsdk.adc.client
        importlib.reload(aladdinsdk.adc.client)
        from aladdinsdk.adc.client import ADCClient

        client = ADCClient()
        mock_conn.is_closed.return_value = True

        client.reconnect()
        mock_conn.close.assert_not_called()
        self.assertEqual(sfc_mock.call_count, 2)
