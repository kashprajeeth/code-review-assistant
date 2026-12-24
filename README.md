# AI Code Review Assistant

A web app that reviews code with the Claude API and reports bugs and style issues.

**Live demo:** https://code-review-assistant-l0ig.onrender.com (the first load can take about a minute)

<img width="1147" height="312" alt="image" src="https://github.com/user-attachments/assets/6e1bbd84-5748-4a50-821a-b0846bf7272e" />



## Features
- Automatically reviews GitHub pull requests with GitHub Actions and posts the findings as a comment ([example](https://github.com/kashprajeeth/code-review-assistant/pull/1))
- <img width="1038" height="683" alt="Screenshot 2026-12-23 124333" src="https://github.com/user-attachments/assets/fc44a23a-9f97-4e69-b61a-6725842c9c22" />

- Paste up to 500 lines of code and get a review summary
- Issues labelled by line number, severity and type
- A suggested fix for each issue
- FastAPI backend with automated tests

## Tech stack
Python, FastAPI, Anthropic API, HTML, CSS, JavaScript, pytest

## Limitations
AI reviews can miss bugs or report false ones, so check suggestions before applying them.


## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
Create a `.env` file with your API credentials:
```env
ANTHROPIC_API_KEY=your_api_key_here
ANTHROPIC_BASE_URL=https://api.anthropic.com  # or https://openrouter.ai/api for OpenRouter
CLAUDE_MODEL=claude-haiku-5-5      # or openrouter/free model name
```

### 3. Run the server
```bash
uvicorn app.main:app --reload
```
The API will be available at `http://localhost:8000`.

### 4. Test the endpoints
```bash
# Health check
curl http://localhost:8000/health

# Code review
curl -X POST http://localhost:8000/review \
  -H "Content-Type: application/json" \
  -d '{"code": "def foo():\n    return 1/0", "language": "python"}'
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check - returns `{"status": "ok"}` |
| POST | `/review` | Review code - accepts `{"code": str, "language": str}` |

## Response Format

```json
{
  "summary": "Brief overall assessment",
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
```

## Error Responses

- `400` - Invalid input (empty code or >500 lines)
- `502` - Upstream API error or invalid model response
