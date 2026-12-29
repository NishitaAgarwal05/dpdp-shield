from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.detection import DETECTOR_VERSION, apply_redaction, find_matches
from app.schemas import Finding, ShieldRequest, ShieldResponse


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Detect and redact synthetic Aadhaar, PAN, UPI, and Indian phone identifiers.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("x-request-id", str(uuid4()))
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
            "request_id": request.headers.get("x-request-id", str(uuid4())),
        },
    )


@app.get("/health/live")
def liveness():
    return {"status": "ok"}


@app.get("/health/ready")
def readiness():
    return {"status": "ready"}


@app.post("/api/v1/shield", response_model=ShieldResponse)
def shield(request: ShieldRequest):
    started = perf_counter()
    matches = find_matches(request.text)

    qualified_matches = [
        match
        for match in matches
        if match.confidence >= settings.confidence_threshold
    ]
    safe_text, decision = apply_redaction(
        request.text,
        qualified_matches,
        request.policy.value,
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
                if request.policy.value == "block"
                else "redacted"
                if request.policy.value == "redact"
                else "allowed"
            ),
            matched_text=None,
        )
        for match in qualified_matches
    ]

    latency_ms = max(0, round((perf_counter() - started) * 1000))
    return ShieldResponse(
        request_id=str(uuid4()),
        decision=decision,
        findings=findings,
        safe_text=safe_text,
        detector_version=DETECTOR_VERSION,
        latency_ms=latency_ms,
    )
