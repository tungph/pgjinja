import logging
from collections.abc import Sequence
from typing import Any

from jinjasql import JinjaSql
from psycopg_pool import AsyncConnectionPool

from .errors import PgJinjaQueryError
from .schemas.pgjinja_settings import PgJinjaSettings
from .shared.common import read_template
from .shared.execution import (
    is_retryable_error,
    prepare_query_from_template,
    sanitize_params,
    validate_model,
)

logger = logging.getLogger(__name__)


class PgJinjaAsync:
    """Async variant of PgJinja backed by psycopg's AsyncConnectionPool."""

    def __init__(self, db_settings: PgJinjaSettings):
        self.settings = db_settings
        self.pool = AsyncConnectionPool(
            conninfo=self.settings.coninfo,
            max_size=self.settings.max_size,
            min_size=self.settings.min_size,
            open=False,
        )
        self._pool_open = False

    async def _open_pool(self) -> None:
        if not self._pool_open:
            await self.pool.open()
            self._pool_open = True
            logger.debug("Opened connection pool to %s", self.settings)

    async def close(self) -> None:
        if self._pool_open:
            await self.pool.close()
            self._pool_open = False
            logger.debug("Closed async connection pool")

    async def _run(
        self,
        query: str,
        params: dict | Sequence = (),
        model: type | None = None,
        max_retries: int = 2,
    ) -> Any:
        if max_retries < 1:
            raise ValueError("max_retries must be at least 1")

        await self._open_pool()
        attempts = 0
        while attempts < max_retries:
            try:
                async with (
                    self.pool.connection() as connection,
                    connection.cursor() as cursor,
                ):
                    await cursor.execute(query, params)
                    if not cursor.description:
                        return cursor.rowcount
                    if model is None:
                        return await cursor.fetchall()
                    headers = [desc[0] for desc in cursor.description]
                    rows = await cursor.fetchall()
                    return [model(**dict(zip(headers, r))) for r in rows]
            except Exception as e:
                retryable = is_retryable_error(e)
                logger.warning(
                    "PgJinja async query failed (retryable=%s) query=%s params=%s model=%s pool_stats=%s",
                    retryable,
                    query,
                    sanitize_params(params),
                    model,
                    self.pool.get_stats(),
                )

                attempts += 1
                if not retryable:
                    raise PgJinjaQueryError(
                        "Async query failed with non-retryable error"
                    ) from e
                if attempts >= max_retries:
                    raise PgJinjaQueryError(
                        "Async query failed after retries exhausted"
                    ) from e
                logger.warning("Retrying query (%s/%s)...", attempts, max_retries)

    async def query(
        self,
        template: str,
        params: dict | None = None,
        model: type | None = None,
        max_retries: int = 2,
    ) -> Any:
        """Async version of `query` with the same return semantics as PgJinja."""
        validated_model = validate_model(model)
        rendered_query, bind_params = prepare_query_from_template(
            self.settings.template_dir,
            template,
            params,
            validated_model,
            read_template_fn=read_template,
            jinja_sql_cls=JinjaSql,
        )
        return await self._run(
            rendered_query, bind_params, validated_model, max_retries
        )
