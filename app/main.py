"""FastAPI application for code review assistant."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .reviewer import review_code


app = FastAPI(title="Code Review Assistant", version="0.1.0")

# The frontend is served by this app, so no CORS headers are needed:
# browsers then block other websites from reading this API.

import time
from collections import defaultdict, deque
from fastapi import Request
from fastapi.responses import JSONResponse

PER_VISITOR_LIMIT = 10  # reviews per hour for one visitor
TOTAL_LIMIT = 60  # reviews per hour for everyone, to protect API credit
visitor_reviews = defaultdict(deque)
all_reviews = deque()


def drop_old(times: deque, now: float) -> None:
    while times and now - times[0] > 3600:
        times.popleft()


@app.middleware("http")
async def limit_reviews(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/review":
        now = time.time()
        # Behind a host's proxy, the visitor's address is in this header.
        forwarded = request.headers.get("x-forwarded-for", "")
        visitor = forwarded.split(",")[0].strip() or (
            request.client.host if request.client else "unknown")
        drop_old(all_reviews, now)
        for key in list(visitor_reviews):
            drop_old(visitor_reviews[key], now)
            if not visitor_reviews[key]:
                del visitor_reviews[key]
        if (len(all_reviews) >= TOTAL_LIMIT
                or len(visitor_reviews.get(visitor, ())) >= PER_VISITOR_LIMIT):
            return JSONResponse(status_code=429, content={"detail": "Hourly review limit reached. Try again later."})
        all_reviews.append(now)
        visitor_reviews[visitor].append(now)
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
def review_endpoint(request: ReviewRequest) -> ReviewResponse:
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
