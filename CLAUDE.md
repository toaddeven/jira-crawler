# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

JIRA Performance Issue Crawler — a Python CLI tool that crawls JIRA for performance-related issues (bugs, features), downloads attachments (Perfetto traces, videos, screenshots, logs), and uses AI (Gemini/OpenAI) to analyze them. Results are stored as a structured knowledge base for AI consumption.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the CLI
python main.py <command> [options]

# Tests
make test              # all tests
make unit-test         # unit tests only
make e2e-test          # e2e tests only
make coverage          # with coverage report
pytest tests/unit/test_jira_client.py -v   # single test file
pytest tests/unit/ -k "test_name" -v       # single test by name
```

## Architecture

**Entry point**: `main.py` — CLI with argparse subcommands (search-labels, analyze-issue, fetch, export-knowledge, etc.)

**Core pipeline**: JIRA search → download attachments → parse issues → AI analysis → knowledge base export

Key modules:
- `jira_client.py` — JIRA API client using `jira` library with built-in rate limiting (`RateLimiter` class, 2 req/s). Handles search by labels/project/text, issue details, comments, and change history.
- `downloader.py` — Attachment downloader with resume support and concurrent downloads.
- `parser.py` — Extracts structured data from raw JIRA issues (title, description, labels, reproduction steps, environment info).
- `storage.py` — Local filesystem storage organized as `projects/<PROJECT>/<YYYY-MM>/<ISSUE-KEY>/`. Maintains a global `index.json`.
- `knowledge_base.py` — Knowledge base management, export, and statistics.
- `knowledge_output.py` — Formats issues into structured JSON for AI agent consumption (`KnowledgeOutput.format_issue()`).

**AI Analyzers** (all use Gemini or OpenAI via config):
- `configurable_analyzer.py` — Base class for all analyzers; loads custom prompts from `analysis_prompts.yaml`.
- `bug_report_analyzer.py` — Analyzes Android bug reports/logs.
- `perfetto_analyzer.py` — Analyzes Perfetto trace files.
- `video_analyzer.py` — Analyzes screen recordings (extracts frames via ffmpeg).
- `gerrit_analyzer.py` — Analyzes Gerrit code changes.
- `feature_analyzer.py` — Analyzes JIRA Features/Epics and their child issues.

## Configuration

Copy `config.yaml.example` to `config.yaml`. Requires:
- JIRA credentials (`jira.url`, `jira.user`, `jira.api_token`)
- AI provider config (`ai.provider`: "gemini" or "openai", `ai.api_key`)
- Optional: Gerrit config, custom prompts via `analysis_prompts.yaml`

Custom analysis prompts can be defined in `analysis_prompts.yaml` (copy from `.example`). Categories: `image_prompts`, `video_prompts`, `bug_report_prompts`, `gerrit_prompts`, `perfetto_prompts`, `feature_prompts`.

## Testing

Tests are in `tests/unit/` and `tests/e2e/`. Pytest markers: `@pytest.mark.slow`, `@pytest.mark.integration`, `@pytest.mark.unit`, `@pytest.mark.e2e`. Config in `pytest.ini`.

## Key Conventions

- All modules use Python `logging` (configured in `main.py`).
- Config is passed as a dict from YAML throughout the codebase — most classes take `config: dict` in `__init__`.
- The project is Android performance-focused; analysis prompts are in Chinese and target Android-specific artifacts (SurfaceFlinger, frame drops, jank, etc.).
- No package structure — all modules are flat in the root directory, imported directly by name.
