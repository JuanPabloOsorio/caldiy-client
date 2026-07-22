---
type: "Guide"
title: "Developer Guide"
description: "Step-by-step guide for setting up and developing the OpenWiki project locally"
---

# Developer Guide

This guide walks you through setting up a local development environment for the OpenWiki project using `uv` as the package manager.

## Prerequisites

- Python 3.10 or higher
- A terminal/shell environment
- Git (for cloning the repository)

## Step 1: Install uv

`uv` is an extremely fast Python package manager written in Rust. Follow these steps based on your operating system:

### macOS / Linux

```bash
# Using curl (recommended)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or using pip
pip install uv
```

### Windows

```powershell
# Using PowerShell (recommended)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Or using pip
pip install uv
```

### Verify Installation

```bash
uv --version
```

You should see output like: `uv 0.x.x`

## Step 2: Clone the Repository

```bash
git clone <repository-url>
cd <repository-name>
```

## Step 3: Create a Virtual Environment

Using `uv`, create a new virtual environment in the project directory:

```bash
# Create a new virtual environment
uv venv

# Activate the virtual environment
# On macOS/Linux:
source .venv/bin/activate

# On Windows:
.venv\Scripts\activate
```

Verify the environment is active:

```bash
which python  # Should point to .venv/bin/python
```

## Step 4: Install Dependencies with uv

### Install from pyproject.toml

If the project uses `pyproject.toml` for dependency management:

```bash
# Sync all dependencies from pyproject.toml
uv sync

# Or install the project in editable mode
uv pip install -e .
```

### Install from requirements.txt

If the project uses a `requirements.txt` file:

```bash
# Install all dependencies
uv pip install -r requirements.txt

# Or with specific options
uv pip install -r requirements.txt --system
```

### Common uv Commands

```bash
# Add a new dependency
uv add <package-name>

# Add a development dependency
uv add --dev <package-name>

# Remove a dependency
uv remove <package-name>

# Update all dependencies
uv sync --upgrade

# Freeze dependencies to requirements.txt
uv pip freeze > requirements.txt
```

## Step 5: Install OpenWiki and Development Requirements

OpenWiki has its own set of dependencies for running and developing:

### Install OpenWiki Package

```bash
# From PyPI
uv pip install openwiki

# From local source (if developing OpenWiki itself)
uv pip install -e /path/to/openwiki
```

### Development Dependencies

Install any additional development tools:

```bash
# Linting and formatting
uv add --dev ruff black

# Testing
uv add --dev pytest pytest-asyncio

# Type checking
uv add --dev mypy
```

## Step 6: Configure Environment Variables

OpenWiki requires certain environment variables for connectors. Create a `.env` file:

```bash
# Copy the example env file
cp .env.example .env

# Or create a new one manually
touch ~/.openwiki/.env
```

### Common Environment Variables

Depending on which connectors you're using, you may need:

```bash
# Notion connector
NOTION_API_KEY=your-notion-integration-token

# Slack connector
SLACK_BOT_TOKEN=your-slack-bot-token
SLACK_TEAM_ID=your-team-id

# GitHub connector
GITHUB_TOKEN=your-github-personal-access-token

# Google connector
GOOGLE_CREDENTIALS_PATH=/path/to/credentials.json
```

## Step 7: Run the Project

### Run OpenWiki

```bash
# Run the main OpenWiki command
openwiki --help

# Run a personal instance with auto-update
openwiki personal --update

# Ingest from all configured connectors
openwiki ingest --all
```

### Development Mode

```bash
# Run with auto-reload (if supported)
openwiki dev

# Or run Python directly
python -m openwiki
```

## Step 8: Run Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=.

# Run specific test file
uv run pytest tests/test_connector.py

# Run in watch mode
uv run pytest --watch
```

## Step 9: Code Quality

```bash
# Format code
uv run ruff format .

# Lint code
uv run ruff check .

# Type check
uv run mypy .

# All checks before committing
uv run ruff format . && uv run ruff check . && uv run mypy .
```

## Uninstalling and Cleaning Up

### Remove Virtual Environment

```bash
# Deactivate the environment
deactivate

# Remove the .venv directory
rm -rf .venv
```

### Uninstall All Packages

```bash
# List installed packages
uv pip list

# Uninstall specific package
uv pip uninstall <package-name>

# Uninstall all packages (be careful!)
uv pip uninstall --all
```

## Troubleshooting

### Common Issues

**`uv: command not found`**

Ensure `uv` is in your PATH. You may need to restart your terminal or run:

```bash
# On macOS/Linux - add to your shell config
export PATH="$HOME/.local/bin:$PATH"

# Or source the install script again
source $HOME/.cargo/env
```

**Permission denied errors**

Never run `uv` with `sudo`. Instead, ensure your virtual environment is set up correctly.

**Outdated dependencies**

```bash
uv pip install --upgrade uv  # Update uv itself
uv pip install --upgrade -r requirements.txt  # Update dependencies
```

**Python version mismatch**

```bash
# Check Python version
python --version

# Recreate virtual environment with specific Python
uv venv --python 3.11
```

## Next Steps

- Read the [Architecture Overview](architecture/overview.md) to understand the project structure
- Explore the [Skills](skills/) directory for development patterns
- Check the [Operations](operations/index.md) guide for error handling
- Review [Integration](integrations/index.md) documentation for connector setup
