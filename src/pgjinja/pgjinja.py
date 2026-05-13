import logging
from collections.abc import Sequence
from typing import Any

from jinjasql import JinjaSql
from psycopg_pool import ConnectionPool

from .errors import PgJinjaQueryError
from .schemas.pgjinja_settings import PgJinjaSettings
from .shared.common import read_template
from .shared.execution import (
    is_retryable_error,
    map_rows,
    prepare_query_from_template,
    sanitize_params,
    validate_model,
)

logger = logging.getLogger(__name__)


class PgJinja:
    """Execute Jinja2 SQL templates against PostgreSQL using a lazy connection pool."""

    def __init__(self, db_settings: PgJinjaSettings):
        self.settings = db_settings
        self.pool = ConnectionPool(
            # ref: https://www.psycopg.org/psycopg3/docs/advanced/pool.html#
            conninfo=self.settings.coninfo,
            max_size=self.settings.max_size,
            min_size=self.settings.min_size,
            open=False,
        )
        self._pool_open = False

    def close(self) -> None:
        if self._pool_open:
            self.pool.close()
            self._pool_open = False
            logger.debug("Closed connection pool")

    def _open_pool(self) -> None:
        if not self._pool_open:
            self.pool.open()
            self._pool_open = True
            logger.debug("Opened connection pool to %s", self.settings)

    def _run(
        self,
        query: str,
        params: dict | Sequence = (),
        model: type | None = None,
        max_retries: int = 2,
    ) -> Any:
        if max_retries < 1:
            raise ValueError("max_retries must be at least 1")

        self._open_pool()
        attempts = 0
        while attempts < max_retries:
            try:
                with (
                    self.pool.connection() as connection,
                    connection.cursor() as cursor,
                ):
                    cursor.execute(query, params)
                    return map_rows(cursor, model)
            except Exception as e:
                retryable = is_retryable_error(e)
                logger.warning(
                    "PgJinja query failed (retryable=%s) query=%s params=%s model=%s pool_stats=%s",
                    retryable,
                    query,
                    sanitize_params(params),
                    model,
                    self.pool.get_stats(),
                )

                attempts += 1
                if not retryable:
                    raise PgJinjaQueryError(
                        "Query failed with non-retryable error"
                    ) from e
                if attempts >= max_retries:
                    raise PgJinjaQueryError(
                        "Query failed after retries exhausted"
                    ) from e
                logger.warning("Retrying query (%s/%s)...", attempts, max_retries)

    def query(
        self,
        template: str,
        params: dict | None = None,
        model: type | None = None,
        max_retries: int = 2,
    ) -> Any:
        """Render and execute a SQL template, optionally mapping rows to a model.

        Returns model instances for SELECT queries when `model` is provided, raw
        row tuples for SELECT queries without a model, and an affected-row count
        for statements without a result set.
        """
        validated_model = validate_model(model)
        rendered_query, bind_params = prepare_query_from_template(
            self.settings.template_dir,
            template,
            params,
            validated_model,
            read_template_fn=read_template,
            jinja_sql_cls=JinjaSql,
        )
        return self._run(rendered_query, bind_params, validated_model, max_retries)
