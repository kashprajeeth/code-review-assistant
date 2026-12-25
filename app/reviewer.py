"""Code review module using Anthropic API."""

import json
import os
from typing import Any

from anthropic import Anthropic, APIError, APIConnectionError, RateLimitError
from dotenv import load_dotenv

load_dotenv()

# Load configuration from environment
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ANTHROPIC_BASE_URL = os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-20241022")

if not ANTHROPIC_API_KEY:
    raise ValueError("ANTHROPIC_API_KEY not set in environment")

client = Anthropic(api_key=ANTHROPIC_API_KEY, base_url=ANTHROPIC_BASE_URL)


SYSTEM_PROMPT = """You are a senior code reviewer. Review the provided code and return a JSON object with this exact structure:

{
  "summary": "Brief overall assessment (2-3 sentences)",
  "issues": [
    {
      "line": 10,
      "severity": "high|medium|low",
      "category": "bug|security|performance|style",
      "problem": "Specific issue description",
      "fix": "Concrete fix suggestion"
    }
  ]
}

Rules:
- Return ONLY valid JSON, no markdown, no extra text
- Be specific: cite line numbers, name the exact problem
- Each code line starts with its number and "| ". That prefix is not part of the code. Copy that number into "line".
- Severity: high = crash/data loss/security hole, medium = logic bug/performance issue, low = style/nitpick
- Category: bug, security, performance, or style
- If no issues found, return empty issues array
- Maximum 10 issues per review"""


def review_code(code: str, language: str) -> dict[str, Any]:
    """
    Review code using Anthropic API.

    Args:
        code: Source code to review
        language: Programming language of the code

    Returns:
        Dict with summary and issues list

    Raises:
        ValueError: If code is empty or too long
        RuntimeError: If API call fails or response is invalid JSON
    """
    # Validate input
    if not code or not code.strip():
        raise ValueError("Code cannot be empty")

    lines = code.splitlines()
    if len(lines) > 500:
        raise ValueError(f"Code too long: {len(lines)} lines (max 500)")

    # Number each line so the model can cite it instead of counting
    numbered = "\n".join(f"{number}| {line}" for number, line in enumerate(lines, 1))
    user_message = f"Language: {language}\n\nCode to review:\n```\n{numbered}\n```"

    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=4000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        # Extract text content from response
        content = "".join(b.text for b in response.content if b.type == "text")

        # Strip markdown code fences if present (e.g., ```json ... ```)
        content = content.strip()
        if content.startswith("```"):
            # Remove opening fence (```json or ```)
            content = content.split("\n", 1)[1] if "\n" in content else ""
            # Remove closing fence (```)
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()

        # Parse JSON response
        try:
            result = json.loads(content)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Model returned invalid JSON: {e}") from e

        # Validate response structure
        if not isinstance(result, dict):
            raise RuntimeError("Model response is not a JSON object")

        if "summary" not in result or "issues" not in result:
            raise RuntimeError("Model response missing required fields (summary, issues)")

        return result

    except (APIError, APIConnectionError, RateLimitError) as e:
        raise RuntimeError(f"Anthropic API error: {e}") from e
    except Exception as e:
        if isinstance(e, RuntimeError):
            raise
        raise RuntimeError(f"Unexpected error during review: {e}") from e
DIFF_SYSTEM_PROMPT = (
    "You are a senior reviewer reviewing a pull request diff. "
    "Focus on bugs, security issues, performance and maintainability. "
    "Don't nitpick formatting. Only comment on added or changed lines "
    "(lines starting with +). Respond with JSON only in this shape: "
    '{"summary": str, "issues": [{"file": str, "line": int, '
    '"severity": "high|medium|low", '
    '"category": "bug|security|performance|style", '
    '"problem": str, "fix": str}]}'
)


def review_diff(diff_text: str) -> dict:
    """Review a unified git diff and return structured JSON issues."""
    if not diff_text or not diff_text.strip():
        return {"summary": "No changes to review.", "issues": []}

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set.")

    base_url = os.getenv("ANTHROPIC_BASE_URL")
    client = Anthropic(api_key=api_key, base_url=base_url) if base_url else Anthropic(api_key=api_key)

    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=4096,
            system=DIFF_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f"Review this unified git diff:\n\n{diff_text}"}],
        )
        content = "".join(b.text for b in response.content if b.type == "text")
        content = content.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1] if "\n" in content else ""
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()

        try:
            result = json.loads(content)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Model returned invalid JSON: {e}") from e

        if not isinstance(result, dict) or "summary" not in result or "issues" not in result:
            raise RuntimeError("Model response missing required fields (summary, issues)")

        return result
    except (APIError, APIConnectionError, RateLimitError) as e:
        raise RuntimeError(f"Anthropic API error: {e}") from e
    except Exception as e:
        if isinstance(e, RuntimeError):
            raise
        raise RuntimeError(f"Unexpected error during diff review: {e}") from e
