import os
from pathlib import Path

import pytest
from psycopg import connect
from psycopg.conninfo import conninfo_to_dict
from pydantic import BaseModel, SecretStr

from pgjinja import PgJinja, PgJinjaSettings


def _dsn_from_env() -> str | None:
    return os.getenv("PGJINJA_TEST_DSN")


@pytest.mark.integration
def test_query_roundtrip_with_real_postgres(tmp_path: Path):
    dsn = _dsn_from_env()
    if not dsn:
        pytest.skip("Set PGJINJA_TEST_DSN to run database integration tests")

    template_dir = tmp_path / "templates"
    template_dir.mkdir()
    (template_dir / "select_users.sql").write_text(
        "SELECT {{ _model_fields_ }} FROM pgjinja_test_users ORDER BY id",
        encoding="utf8",
    )

    with connect(dsn, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS pgjinja_test_users")
            cur.execute(
                "CREATE TABLE pgjinja_test_users (id int primary key, name text not null)"
            )
            cur.execute(
                "INSERT INTO pgjinja_test_users (id, name) VALUES (1, 'A'), (2, 'B')"
            )

    parsed = conninfo_to_dict(dsn)
    settings = PgJinjaSettings(
        user=str(parsed.get("user", "postgres")),
        password=SecretStr(str(parsed.get("password", ""))),
        host=str(parsed.get("host", "localhost")),
        port=int(parsed.get("port", 5432)),
        dbname=str(parsed.get("dbname", "postgres")),
        template_dir=template_dir,
    )

    class User(BaseModel):
        id: int
        name: str

    client = PgJinja(settings)
    try:
        rows = client.query("select_users.sql", model=User)
        assert [row.id for row in rows] == [1, 2]
        assert [row.name for row in rows] == ["A", "B"]
    finally:
        client.close()
