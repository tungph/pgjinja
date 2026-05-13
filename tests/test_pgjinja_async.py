from unittest.mock import AsyncMock, Mock, patch

import pytest
from psycopg import OperationalError
from psycopg_pool import AsyncConnectionPool

from pgjinja import PgJinjaAsync, PgJinjaQueryError


class TestPgJinjaAsyncInitialization:
    def test_async_initialization_with_valid_settings(self, valid_db_settings):
        """Test that PgJinjaAsync initializes with valid DBSettings."""
        client = PgJinjaAsync(valid_db_settings)

        assert client.settings == valid_db_settings
        assert isinstance(client.pool, AsyncConnectionPool)
        assert client.pool.conninfo == valid_db_settings.coninfo
        assert client.pool.max_size == valid_db_settings.max_size
        assert client.pool.min_size == valid_db_settings.min_size

    def test_async_has_expected_client_contract(self, valid_db_settings):
        """Test that PgJinjaAsync exposes the expected public client interface."""
        client = PgJinjaAsync(valid_db_settings)

        assert hasattr(client, "settings")
        assert hasattr(client, "pool")
        assert hasattr(client, "query")
        assert hasattr(client, "close")


class TestPgJinjaAsyncConnectionPooling:
    @pytest.mark.asyncio
    async def test_async_pool_opening_lazy(self, valid_db_settings):
        """Test that async connection pool opens lazily when first query is executed."""
        client = PgJinjaAsync(valid_db_settings)
        mock_pool = AsyncMock()
        client.pool = mock_pool

        await client._open_pool()

        mock_pool.open.assert_called_once()
        assert client._pool_open is True

    @pytest.mark.asyncio
    async def test_async_pool_not_reopened_if_already_open(self, valid_db_settings):
        """Test that async pool is not reopened if already open."""
        client = PgJinjaAsync(valid_db_settings)
        mock_pool = AsyncMock()
        client.pool = mock_pool
        client._pool_open = True

        await client._open_pool()

        mock_pool.open.assert_not_called()


class TestPgJinjaAsyncErrorHandling:
    @pytest.mark.asyncio
    @patch("pgjinja.pgjinja_async.read_template")
    async def test_async_error_handling_file_not_found(
        self, mock_read_template, valid_db_settings
    ):
        """Test that async FileNotFoundError is properly raised for missing templates."""
        mock_read_template.side_effect = FileNotFoundError("Template not found")

        client = PgJinjaAsync(valid_db_settings)

        with pytest.raises(FileNotFoundError, match="Template not found"):
            await client.query("nonexistent.sql")

    # @pytest.mark.asyncio
    # @patch('pgjinja.pgjinja_async.read_template')
    # @patch('jinjasql.JinjaSql')
    # async def test_async_error_handling_invalid_template(self, mock_jinja_sql, mock_read_template, valid_db_settings):
    #     """Test that async JinjaSQL errors are properly handled."""
    #     mock_read_template.return_value = "SELECT * FROM users WHERE invalid {{ unclosed"
    #     mock_jinja = Mock()
    #     mock_jinja_sql.return_value = mock_jinja
    #     mock_jinja.prepare_query.side_effect = Exception("Invalid template")
    #
    #     client = PgJinjaAsync(valid_db_settings)
    #
    #     with pytest.raises(Exception, match="Invalid template"):
    #         await client.query("invalid.sql")

    @pytest.mark.asyncio
    async def test_async_error_handling_invalid_model_type(self, valid_db_settings):
        """Test that async TypeError is raised for invalid model types."""
        client = PgJinjaAsync(valid_db_settings)

        class NotABaseModel:
            pass

        with pytest.raises(
            TypeError, match="model must be a subclass of pydantic.BaseModel or None"
        ):
            await client.query("users.sql", {}, NotABaseModel)

    @pytest.mark.asyncio
    async def test_async_error_handling_invalid_max_retries(self, valid_db_settings):
        """Test that ValueError is raised for invalid async retry counts."""
        client = PgJinjaAsync(valid_db_settings)

        with pytest.raises(ValueError, match="max_retries must be at least 1"):
            await client._run("SELECT 1", max_retries=0)

    @pytest.mark.asyncio
    async def test_async_non_retryable_errors_fail_immediately(self, valid_db_settings):
        """Test that non-retryable async errors are not retried."""
        client = PgJinjaAsync(valid_db_settings)
        mock_pool = Mock()
        mock_pool.connection.side_effect = Exception("Non-retryable async failure")
        mock_pool.get_stats.return_value = {"mock": "stats"}
        client.pool = mock_pool
        client._pool_open = True

        with pytest.raises(Exception, match="non-retryable error"):
            await client._run("SELECT 1", max_retries=3)

        assert mock_pool.connection.call_count == 1

    @pytest.mark.asyncio
    async def test_async_error_logging_redacts_params(self, valid_db_settings, caplog):
        """Test that async query logs do not include raw secret param values."""
        client = PgJinjaAsync(valid_db_settings)
        mock_pool = Mock()
        mock_pool.connection.side_effect = OperationalError("Connection error")
        mock_pool.get_stats.return_value = {"mock": "stats"}
        client.pool = mock_pool
        client._pool_open = True

        with caplog.at_level("WARNING"):
            with pytest.raises(PgJinjaQueryError):
                await client._run(
                    "SELECT 1 WHERE token = %s",
                    params={"token": "very-secret-token"},
                    max_retries=1,
                )

        assert "very-secret-token" not in caplog.text
        assert "'token': '***'" in caplog.text
