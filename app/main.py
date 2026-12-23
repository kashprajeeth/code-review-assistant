"""FastAPI application for code review assistant."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .reviewer import review_code


app = FastAPI(title="Code Review Assistant", version="0.1.0")

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import time
from collections import deque
from fastapi import Request
from fastapi.responses import JSONResponse

recent_reviews = deque()


@app.middleware("http")
async def limit_reviews(request: Request, call_next):
    if request.method == "POST":
        now = time.time()
        while recent_reviews and now - recent_reviews[0] > 3600:
            recent_reviews.popleft()
        if len(recent_reviews) >= 20:
            return JSONResponse(status_code=429, content={"detail": "Hourly review limit reached. Try again later."})
        recent_reviews.append(now)
    return await call_next(request)

class ReviewRequest(BaseModel):
    """Request model for code review endpoint."""
    code: str
    language: str


class ReviewResponse(BaseModel):
    """Response model for code review endpoint."""
    summary: str
    issues: list[dict]


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/review", response_model=ReviewResponse)
async def review_endpoint(request: ReviewRequest) -> ReviewResponse:
    """
    Review code and return issues.

    Args:
        request: ReviewRequest with code and language

    Returns:
        ReviewResponse with summary and issues

    Raises:
        HTTPException: 400 for invalid input, 502 for API/parsing errors
    """
    try:
        result = review_code(request.code, request.language)
        return ReviewResponse(**result)
    except ValueError as e:
        # Input validation errors (empty code, too long)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        # API errors or JSON parsing errors
        raise HTTPException(status_code=502, detail=str(e)) from e
from fastapi.staticfiles import StaticFiles
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
