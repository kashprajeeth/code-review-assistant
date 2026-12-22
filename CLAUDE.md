# Code Review Assistant

## Goal
AI-powered code review tool: web app + GitHub PR bot, using the Claude API.

## Stack
- Python 3.11+, FastAPI, Anthropic SDK, pytest
- Run server: uvicorn app.main:app --reload

## Rules
- Never hardcode or print the API key. Load ANTHROPIC_API_KEY and ANTHROPIC_BASE_URL from .env via python-dotenv.
- Model name comes from env var CLAUDE_MODEL (default: openrouter/free).
- Keep code simple and commented, this is a student project.
- Run pytest before saying a task is done.

## Frontend rules
- Plain HTML/CSS/JS in /frontend. No frameworks, no build step.
- Call the API with a relative URL: fetch('/review'), never http://localhost.
- Render all model output with textContent, never innerHTML (prevents XSS).
- Must work on mobile screens and in light/dark mode.
