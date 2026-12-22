"""Tests for the code review assistant."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_200():
    """Test /health returns 200 with status ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_review_rejects_empty_code():
    """Test /review rejects empty code with 400."""
    response = client.post("/review", json={"code": "", "language": "python"})
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_review_rejects_whitespace_only_code():
    """Test /review rejects whitespace-only code with 400."""
    response = client.post("/review", json={"code": "   \n\t\n  ", "language": "python"})
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_review_rejects_code_over_500_lines():
    """Test /review rejects code over 500 lines with 400."""
    long_code = "\n".join([f"line {i}" for i in range(501)])
    response = client.post("/review", json={"code": long_code, "language": "python"})
    assert response.status_code == 400
    detail = response.json()["detail"].lower()
    assert "too long" in detail or "500" in detail


def test_review_accepts_exactly_500_lines():
    """Test /review accepts exactly 500 lines."""
    code_500 = "\n".join([f"line {i}" for i in range(500)])

    with patch("app.main.review_code") as mock_review:
        mock_review.return_value = {"summary": "OK", "issues": []}
        response = client.post("/review", json={"code": code_500, "language": "python"})

    assert response.status_code == 200


def test_review_returns_expected_json_shape():
    """Test /review returns expected JSON shape with mocked Anthropic client."""
    mock_response = {
        "summary": "Code has a division by zero bug",
        "issues": [
            {
                "line": 2,
                "severity": "high",
                "category": "bug",
                "problem": "Division by zero on line 2",
                "fix": "Add a check for zero denominator"
            }
        ]
    }

    with patch("app.main.review_code") as mock_review:
        mock_review.return_value = mock_response
        response = client.post(
            "/review",
            json={"code": "def foo():\n    return 1/0", "language": "python"}
        )

    assert response.status_code == 200
    data = response.json()
    assert "summary" in data
    assert isinstance(data["summary"], str)
    assert "issues" in data
    assert isinstance(data["issues"], list)
    assert len(data["issues"]) == 1
    issue = data["issues"][0]
    assert "line" in issue
    assert isinstance(issue["line"], int)
    assert "severity" in issue
    assert issue["severity"] in ("high", "medium", "low")
    assert "category" in issue
    assert issue["category"] in ("bug", "security", "performance", "style")
    assert "problem" in issue
    assert isinstance(issue["problem"], str)
    assert "fix" in issue
    assert isinstance(issue["fix"], str)


def test_review_handles_api_error():
    """Test /review returns 502 when Anthropic API raises an error."""
    with patch("app.main.review_code") as mock_review:
        mock_review.side_effect = RuntimeError("Anthropic API error: connection failed")
        response = client.post(
            "/review",
            json={"code": "def foo():\n    return 1/0", "language": "python"}
        )

    assert response.status_code == 502
    assert "anthropic api error" in response.json()["detail"].lower()


def test_review_handles_invalid_json_from_model():
    """Test /review returns 502 when model returns invalid JSON."""
    with patch("app.main.review_code") as mock_review:
        mock_review.side_effect = RuntimeError("Model returned invalid JSON: Expecting value")
        response = client.post(
            "/review",
            json={"code": "def foo():\n    return 1/0", "language": "python"}
        )

    assert response.status_code == 502
    assert "invalid json" in response.json()["detail"].lower()


def test_review_handles_validation_error():
    """Test /review returns 400 for validation errors from reviewer."""
    with patch("app.main.review_code") as mock_review:
        mock_review.side_effect = ValueError("Code cannot be empty")
        response = client.post(
            "/review",
            json={"code": "def foo():\n    return 1/0", "language": "python"}
        )

    assert response.status_code == 400