# pgjinja

A Python library that renders Jinja2 SQL templates and runs them on PostgreSQL through psycopg3, sync or async, returning tuples or Pydantic models. Published on PyPI. How to use it: `README.md`.

## Layout

Python 3.11+, uv, Hatchling.

- `src/pgjinja/pgjinja.py`, `pgjinja_async.py`: the clients, `PgJinja` and `PgJinjaAsync`. Each owns its connection pool and its retry loop.
- `src/pgjinja/shared/`: `common.py` reads templates and lists model fields (both cached); `execution.py` prepares the query, maps rows, redacts parameters for the log and decides which errors are retried.
- `src/pgjinja/schemas/pgjinja_settings.py`: `PgJinjaSettings`, the connection and pool settings.
- `src/pgjinja/errors.py`: `PgJinjaError` and `PgJinjaQueryError`.
- `tests/`: pytest, with shared fixtures in `conftest.py`. Only `test_integration_db.py` needs a database.
- `examples/`: a runnable example; it reads `examples/config.ini` (git-ignored, copy `config.ini.example`).

## Invariants

- The two clients behave the same: a change to one goes into the other.
- The pool opens on the first query, never in the constructor. Whoever creates a client closes it.
- Values reach PostgreSQL as bind parameters through JinjaSql, never pasted into the SQL.
- Logs never show parameter values: pass them through `sanitize_params`.
- Only connection-type errors (`RETRYABLE_ERRORS`) are retried. A failed query raises `PgJinjaQueryError` with the original error as its cause.
- `query` returns model instances with a model, tuples without one, and the affected-row count for a statement with no result set.
- With a model, templates get `_model_fields_`: its column list, using string validation aliases.

## Commands

```sh
make install          # uv sync
make test-fast        # run by the pre-commit hook: every test that needs no database, within 60 s
make test             # every test; the database one is skipped without PGJINJA_TEST_DSN
make test-foreground  # none here
make hooks            # once per clone: turns on the pre-commit hook
make lint             # ruff: fixes lint and reformats
make coverage         # tests with a coverage report
make build            # wheel and sdist in dist/
make run-example      # needs examples/config.ini and a database
```

## Testing behavior

- One file or test: `uv run python -m pytest tests/test_common.py -k <name>`. Always `python -m pytest`: a venv whose folder moved has broken scripts, and uv would then run whatever pytest is on `PATH`.
- Tests that need a real database get `@pytest.mark.integration`, so `make test-fast` leaves them out. `PGJINJA_TEST_DSN` must point to a throwaway database: the test drops and recreates the table `pgjinja_test_users`.
- Async tests need no marker (`asyncio_mode = "auto"`).

## Rules for agents

- Commit on `main`, then push. The repo is public: no secrets or private details in code, docs or commit messages.
- `make test` runs after your turn (`~/GitHub/tungph/CLAUDE.md` › Tests); the pre-commit hook's `make test-fast` is enough to commit.
- The pre-commit hook runs `.scripts/check-docs` and ruff's lint and format checks on every commit, Markdown code samples included, then `make test-fast` when the commit touches code. If ruff refuses, run `make lint`. CI installs the newest ruff, so keep the one on `PATH` up to date.
- Never run `make publish`, `make publish-test`, `make github-release` or `make release` unless asked: they publish.
- A release changes the version in both `pyproject.toml` and `src/pgjinja/__init__.py`, and adds its entry to `CHANGELOG.md`.

## Docs

The code is the source of truth: read the code and tests first. Docs hold only what the code can't say, each fact in one place:

- **A comment beside the code:** why it is the way it is, never what it does. Write a rejected option as `Not X: Y`, where X would go.
- **A test:** a rule the code must keep.
- **`README.md`:** what it is, how to run and develop it, current decisions that span the codebase (Decisions) and open work (Open: one line per item, deleted when done).
- **`CONTEXT.md`:** vocabulary, once there are terms worth settling. Use its terms in code, docs and commits.
- **`AGENTS.md`:** the layout, invariants, rules and workflow for agents.
- **`CHANGELOG.md`:** what each published version changed, for users. It stays.

Rules:

- Add no other doc files: no ADRs, design docs or plans, whatever a skill says. `.scripts/check-docs` refuses any `*.md` that is neither one of these nor in its `DOCS` line.
- Never restate signatures, schemas, file layouts or step-by-step behavior in prose. Cite a type or a test, never a doc.
- When a change makes a doc line or comment false, fix or delete it in the same commit.
