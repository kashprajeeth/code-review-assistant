# AI Code Review Assistant

Paste your code and get a review: bugs, security flaws, performance and style issues, each with a line number and a suggested fix. It also reviews GitHub pull requests automatically.

**Live demo:** https://code-review-assistant-l0ig.onrender.com (the first load can take about a minute)

![The app showing a review and quality score](docs/screenshot.png)

## Features

- Review up to 500 lines of code, with a summary and issues ranked high, medium or low
- A quality score, an issues-by-category chart and a score history saved in your browser
- Line numbers in the editor, matching the lines cited in the review
- Pull request reviews with GitHub Actions, posted as a comment ([example](https://github.com/kashprajeeth/code-review-assistant/pull/1))
- Hourly rate limits (10 per visitor, 60 in total) to protect API credit

<img width="1038" alt="Automated review comment on a pull request" src="https://github.com/user-attachments/assets/fc44a23a-9f97-4e69-b61a-6725842c9c22" />

## How it works

1. The browser sends your code to the FastAPI backend.
2. The backend numbers each line, so the model can cite lines instead of counting them.
3. The model returns JSON through an Anthropic-compatible API (Anthropic or OpenRouter).
4. The page shows the summary, score, charts and issues.

## Tech stack

Python, FastAPI, Anthropic SDK, HTML, CSS, JavaScript, pytest, GitHub Actions, Render

## Run it locally

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```env
ANTHROPIC_API_KEY=your_api_key_here
ANTHROPIC_BASE_URL=https://api.anthropic.com   # or https://openrouter.ai/api
CLAUDE_MODEL=claude-haiku-5-5                  # or an OpenRouter model name
```

Start the server, then open http://localhost:8000:

```bash
uvicorn app.main:app --reload
```

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/review` | Body: `{"code": "...", "language": "python"}` |

The response has a `summary` and a list of `issues`, each with `line`, `severity`, `category`, `problem` and `fix`.

Errors: `400` for empty or over-long code, `429` when the hourly limit is reached, `502` if the model call fails or returns invalid JSON.

## Testing

```bash
pytest                       # automated tests
python scripts/evaluate.py   # checks how many of 10 planted bugs are caught (uses API calls)
```

## Limitations

AI reviews can miss bugs or report false ones, so check suggestions before applying them.
