# Makefile for Python project management

# .PHONY declaration prevents conflicts with files of the same name
.PHONY: install test coverage clean lint format lint-format build publish-test publish run-example github-release help default release

.DEFAULT_GOAL := default
# Default target - runs clean, install, lint, test in sequence
default: clean install lint test
	@echo "Default sequence completed: clean, install, lint, test"

# Install project dependencies
install:
	uv sync

# Run tests
test:
	uv sync --group dev
	uv run pytest

# Run tests with coverage report
coverage:
	uv sync --group dev
	uv run pytest --cov=src/pgjinja --cov-report=term-missing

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
	@echo "  test    - Run tests"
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
