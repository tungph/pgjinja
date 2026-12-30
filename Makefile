# Makefile for Python project management

# .PHONY declaration prevents conflicts with files of the same name
.PHONY: install test-fast test test-foreground hooks coverage clean lint format lint-format build publish-test publish run-example github-release help default release

.DEFAULT_GOAL := default
# Default target - runs clean, install, lint, test in sequence
default: clean install lint test
	@echo "Default sequence completed: clean, install, lint, test"

# Install project dependencies
install:
	uv sync

# `python -m`: a venv whose folder moved has broken scripts, and uv would then run whatever pytest is on PATH.
TESTS      := uv run python -m pytest
TEST_LIMIT ?= 60

# Run by the pre-commit hook: syncs the venv, then every test that needs no database within 60 s
test-fast:
	uv sync --group dev
	@.scripts/time-limit.pl $(TEST_LIMIT) $(TESTS) -m "not integration" || { s=$$?; \
	[ $$s -ne 124 ] || echo "test-fast: tests ran past $(TEST_LIMIT) s and were stopped; slow tests must move to \`make test\`" >&2; exit $$s; }

# Every quiet test; the `integration` ones need a Postgres in PGJINJA_TEST_DSN and are skipped without it
test:
	uv sync --group dev
	$(TESTS)

# Tests that take the screen, keyboard or clipboard
test-foreground:
	@echo "test-foreground: this repo has none"

# Turn on .githooks: pre-commit checks the docs rules, lint and format, then runs test-fast on code changes
hooks:
	git config core.hooksPath .githooks

# Run tests with coverage report
coverage:
	uv sync --group dev
	$(TESTS) --cov=src/pgjinja --cov-report=term-missing

# Clean up compiled Python files and cache directories
clean:
	@echo "Cleaning up Python cache files..."
	@find . -type d -name __pycache__ -exec rm -rf {} +
	@find . -type f -name "*.pyc" -delete
	@find . -type d -name ".pytest_cache" -exec rm -rf {} +
	@find . -type d -name ".ruff_cache" -exec rm -rf {} +
	@find . -type f -name ".coverage" -delete
	@find . -type d -name ".tox" -exec rm -rf {} +
	@find . -type d -name "*.egg-info" -exec rm -rf {} +
	@find . -type d -name "*.egg" -exec rm -rf {} +

lint:
	ruff check --fix .
	ruff format .

# Format only
format:
	ruff format .

# Run both linting and formatting
lint-format: lint
	@echo "Linting and formatting completed!"

# Build distribution packages
build: clean
	@echo "Building distribution packages..."
	@rm -rf dist
	@uv build

publish-test: build
	@echo "Publishing to TestPyPI..."
	@uv publish --repository testpypi --token $(TEST_PYPI_TOKEN)

publish: clean
	@echo "Building distribution packages..."
	@rm -rf dist
	@uv build
	@echo "Publishing to PyPI..."
	@uv publish --token $(PYPI_TOKEN)
	$(MAKE) clean

# Create GitHub release with built packages
github-release: clean
	@echo "Creating GitHub release..."
	@# Extract version from pyproject.toml
	$(eval VERSION := $(shell grep '^version = ' pyproject.toml | sed 's/version = "\(.*\)"/\1/'))
	@echo "Version: $(VERSION)"
	@# Check if gh CLI is installed
	@which gh > /dev/null || { echo "Error: GitHub CLI (gh) is not installed. Install it with: brew install gh"; exit 1; }
	@# Check if we're authenticated with GitHub
	@gh auth status > /dev/null 2>&1 || { echo "Error: Not authenticated with GitHub. Run: gh auth login"; exit 1; }
	@# Build distribution packages
	@echo "Building distribution packages..."
	@rm -rf dist
	@uv build
	@# Create git tag if it doesn't exist
	@if ! git tag | grep -q "^v$(VERSION)$$"; then \
		echo "Creating git tag v$(VERSION)..."; \
		git tag v$(VERSION); \
		git push origin v$(VERSION); \
	else \
		echo "Tag v$(VERSION) already exists"; \
	fi
	@# Create GitHub release
	@echo "Creating GitHub release v$(VERSION)..."
	@gh release create v$(VERSION) \
		--title "Release v$(VERSION)" \
		--notes "Release version $(VERSION)" \
		--draft=false \
		dist/* || { echo "Release may already exist or failed to create"; }
	@echo "GitHub release v$(VERSION) created successfully!"
	@echo "View at: https://github.com/tungph/pgjinja/releases/tag/v$(VERSION)"
	$(MAKE) clean

release: publish github-release
	@echo "Release process completed successfully!"

# Run the merchant example script
run-example:
	@echo "Running merchant example script..."
	@uv run python examples/merchant_example.py
	@if [ -n "$$SLACK_WEBHOOK_URL" ]; then \
		curl -X POST -H 'Content-type: application/json' --data '{"text":"[pgjinja] EXECUTION DONE!"}' "$$SLACK_WEBHOOK_URL"; \
	fi

# Show help information
help:
	@echo "Available targets:"
	@echo "  install - Install Python dependencies using uv"
	@echo "  test-fast - Run the tests that need no database, within 60 s (the pre-commit hook runs it)"
	@echo "  test    - Run every quiet test; database tests need PGJINJA_TEST_DSN"
	@echo "  test-foreground - Run tests that take the screen or keyboard (none here)"
	@echo "  hooks   - Turn on the pre-commit hook"
	@echo "  coverage - Run tests with coverage report"
	@echo "  clean   - Clean up Python cache files"
	@echo "  lint    - Run code linting with ruff"
	@echo "  format  - Format code with ruff"
	@echo "  lint-format - Run both linting and formatting with ruff"
	@echo "  build   - Build distribution packages"
	@echo "  publish-test - Publish package to TestPyPI"
	@echo "  publish - Publish package to PyPI"
	@echo "  github-release - Create GitHub release with built packages"
	@echo "  run-example - Run the merchant example script at ./examples/merchant_example.py"
	@echo "  help    - Show this help message"
