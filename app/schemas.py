from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Policy(StrEnum):
    ALLOW = "allow"
    REDACT = "redact"
    BLOCK = "block"


class DownstreamAction(StrEnum):
    NONE = "none"
    LLM = "llm"


class ShieldRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=20_000)
    policy: Policy = Policy.REDACT
    downstream_action: DownstreamAction = DownstreamAction.NONE


class Finding(BaseModel):
    entity: Literal["aadhaar", "pan", "upi", "phone"]
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    action: Literal["redacted", "blocked", "allowed"]
    matched_text: str | None = None


class ShieldResponse(BaseModel):
    request_id: str
    decision: Literal["allow", "redact", "block"]
    findings: list[Finding]
    safe_text: str
    detector_version: str
    latency_ms: int = Field(ge=0)
