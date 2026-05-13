# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Python 3.14 support (trove classifier; CI already tests 3.14).

## [3.2.0] - 2026-05-13

### Changed
- `PgJinjaSettings.dbname` default changed from `"public"` (a schema name) to `"postgres"` (the conventional default database).
- Async client now reuses shared retry/error helpers; sync and async clients track pool open state via an internal flag instead of the private `pool._opened` attribute.
- Sync and async `query()` methods now forward `max_retries` to `_run`.
- Pytest coverage flags moved out of default `addopts` into a dedicated `make coverage` target so `make test` runs lean.
- `prepare_query_from_template` and `map_rows` now have explicit return type hints; query type relaxed from `LiteralString` to `str` to match jinjasql's actual output.

### Fixed
- `Makefile` `clean` target now removes the `.coverage` file (was incorrectly looking for a directory). Also cleans `.ruff_cache`.
- `get_model_fields` annotation corrected from invalid `type(BaseModel)` to `type[BaseModel]`.
- `examples/merchant_example.py` now closes the async pool in a `finally` block, matching README guidance.

### Removed
- `PgJinjaAsync.__del__` warning — relying on `__del__` for cleanup is unreliable; close the client explicitly in your shutdown path.

## [3.1.0] - 2025-03-21

### Changed
- Minor version bump to publish new release artifacts to PyPI (3.0.1 files were already uploaded)

## [3.0.1] - 2023-07-01

### Fixed
- Prepared fix version release with version number updates
- Ensured consistency across all project files

## [3.0.0] - 2025-06-28

### Breaking Changes
- Renamed `DBSettings` to `PgJinjaSettings` for better naming consistency
- Updated class references in all modules to use the new name
- Renamed settings file from `db_settings.py` to `pgjinja_settings.py`

## [2.1.0] - 2025-06-27

### Added
- New minor version release

## [2.0.1] - 2025-06-27

### Fixed
- Refactored PgJinjaAsync with explicit close method for better resource management
- Removed redundant unit tests and improved test structure
- Enhanced documentation with better examples

## [2.0.0] - 2025-06-27

### Breaking Changes
- Major version bump to 2.0.0

## [1.4.4] - 2025-04-02

## [1.4.3] - 2025-03-31

## [1.4.2] - 2025-03-31
## [1.4.1] - 2025-03-28

### Changed
- Updated Python requirement from >=3.8 to >=3.11

## [1.4.0] - 2025-03-28

### Added
- Handle OperationalError in database query execution

### Changed
- Linting: Standardize string quotes and format spacing

## [1.3.0] - 2025-03-27

### Added
- Add PgModel class with database operation methods
- Refactor model field extraction logic in pgjinja.py

## [1.2.0] - 2025-03-26

### Changed
- Minor release bump

## [1.1.0] - 2025-03-26

### Added
- Added tool.hatch.build configuration for better package builds

## [1.0.0] - 2025-03-26

### Breaking Changes
- Bump version to 1.0.0 for stable API release

### Changed
- Renamed `postgres.py` to `pgjinja.py` for better module name consistency

## [0.1.0] - 2025-03-26

### Added
- Initial project structure
- Basic functionality
- Initial release

[Unreleased]: https://github.com/tungph/pgjinja/compare/v3.2.0...HEAD
[3.2.0]: https://github.com/tungph/pgjinja/compare/v3.1.0...v3.2.0
[3.1.0]: https://github.com/tungph/pgjinja/compare/v3.0.1...v3.1.0
[3.0.1]: https://github.com/tungph/pgjinja/compare/v3.0.0...v3.0.1
[3.0.0]: https://github.com/tungph/pgjinja/compare/v2.1.0...v3.0.0
[2.1.0]: https://github.com/tungph/pgjinja/compare/v2.0.1...v2.1.0
[2.0.1]: https://github.com/tungph/pgjinja/compare/v2.0.0...v2.0.1
[2.0.0]: https://github.com/tungph/pgjinja/compare/v1.4.4...v2.0.0
[1.4.4]: https://github.com/tungph/pgjinja/compare/v1.4.3...v1.4.4
[1.4.3]: https://github.com/tungph/pgjinja/compare/v1.4.2...v1.4.3
[1.4.2]: https://github.com/tungph/pgjinja/compare/v1.4.1...v1.4.2
[1.4.1]: https://github.com/tungph/pgjinja/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/tungph/pgjinja/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/tungph/pgjinja/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/tungph/pgjinja/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/tungph/pgjinja/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/tungph/pgjinja/compare/v0.1.0...v1.0.0
[0.1.0]: https://github.com/tungph/pgjinja/releases/tag/v0.1.0
