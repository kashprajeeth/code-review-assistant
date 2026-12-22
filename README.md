# Code Review Assistant

An AI-powered tool that reviews code and pull requests using the Claude API.

## Status
Work in progress.

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
Create a `.env` file with your API credentials:
```env
ANTHROPIC_API_KEY=your_api_key_here
ANTHROPIC_BASE_URL=https://api.anthropic.com  # or https://openrouter.ai for OpenRouter
CLAUDE_MODEL=claude-3-5-sonnet-20241022       # or openrouter/free model name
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