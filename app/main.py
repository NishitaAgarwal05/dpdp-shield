from collections import Counter
from time import perf_counter
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.detection import DETECTOR_VERSION, apply_redaction, find_matches
from app.models import ShieldAudit
from app.rate_limit import SlidingWindowRateLimiter
from app.schemas import Finding, ShieldRequest, ShieldResponse


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Detect and redact synthetic Aadhaar, PAN, UPI, and Indian phone identifiers.",
)
app.state.rate_limiter = SlidingWindowRateLimiter(limit=60, window_seconds=60)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = str(uuid4())
    request.state.request_id = request_id
    retry_after = (
        app.state.rate_limiter.check_request()
        if request.method == "POST" and request.url.path == "/api/v1/shield"
        else None
    )
    if retry_after is not None:
        response = JSONResponse(
            status_code=429,
            content={
                "code": "rate_limit_exceeded",
                "message": "Too many requests; try again shortly",
                "request_id": request_id,
            },
            headers={"Retry-After": str(retry_after)},
        )
    else:
        response = await call_next(request)
    response.headers["x-request-id"] = request_id
    return response


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "code": "internal_error",
            "message": "An unexpected error occurred",
            "request_id": getattr(request.state, "request_id", str(uuid4())),
        },
    )


@app.get("/health/live")
def liveness():
    return {"status": "ok"}


@app.get("/health/ready")
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "database_unavailable"},
        ) from exc
    return {"status": "ready"}


@app.post("/api/v1/shield", response_model=ShieldResponse)
def shield(
    payload: ShieldRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    started = perf_counter()
    matches = find_matches(payload.text)

    qualified_matches = [
        match
        for match in matches
        if match.confidence >= settings.confidence_threshold
    ]
    safe_text, decision = apply_redaction(
        payload.text,
        qualified_matches,
        payload.policy.value,
        settings.redact_with,
    )

    findings = [
        Finding(
            entity=match.entity,
            start=match.start,
            end=match.end,
            confidence=match.confidence,
            action=(
                "blocked"
                if payload.policy.value == "block"
                else "redacted"
                if payload.policy.value == "redact"
                else "allowed"
            ),
            matched_text=None,
        )
        for match in qualified_matches
    ]

    latency_ms = max(0, round((perf_counter() - started) * 1000))
    request_id = request.state.request_id
    response = ShieldResponse(
        request_id=request_id,
        decision=decision,
        findings=findings,
        safe_text=safe_text,
        detector_version=DETECTOR_VERSION,
        latency_ms=latency_ms,
    )
    db.add(
        ShieldAudit(
            request_id=request_id,
            policy=payload.policy.value,
            decision=decision,
            detector_version=DETECTOR_VERSION,
            latency_ms=latency_ms,
            finding_counts=dict(Counter(finding.entity for finding in findings)),
        )
    )
    try:
        db.commit()
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "audit_persistence_unavailable"},
        ) from exc
    return response
