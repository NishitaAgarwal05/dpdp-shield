from __future__ import annotations

import re
from dataclasses import dataclass


DETECTOR_VERSION = "1.1.0"


@dataclass(frozen=True)
class Match:
    entity: str
    start: int
    end: int
    confidence: float


AADHAAR_PATTERN = re.compile(
    r"(?<!\d)(?:[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}|[2-9]\d{11})(?!\d)"
)
PAN_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])[A-Z]{5}[0-9]{4}[A-Z](?![A-Za-z0-9])",
    re.IGNORECASE | re.ASCII,
)
UPI_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_.-])[A-Za-z0-9][A-Za-z0-9._-]{1,30}@"
    r"(?:okaxis|oksbi|okhdfcbank|okicici|ybl|ibl|axl|paytm|upi|"
    r"airtel|jio|fbl|sbi|hdfcbank|axisbank|icici|kotak|amazonpay)"
    r"(?![A-Za-z0-9.-])",
    re.IGNORECASE | re.ASCII,
)
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:"
    r"\+91[\s-]*(?:[6-9](?:[\s-]?\d){9})|"
    r"(?:91[\s-]*|0)?[6-9]\d{9}|"
    r"[6-9](?:[\s-]?\d){9}"
    r")(?!\d)"
)


def _aadhaar_checksum(digits: str) -> bool:
    if len(digits) != 12:
        return False
    if len(set(digits)) == 1:
        return False

    multiplication = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
        [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
        [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
        [6, 5, 9, 8, 7, 1, 2, 0, 4, 3],
        [7, 6, 5, 9, 8, 2, 3, 1, 0, 4],
        [8, 7, 6, 5, 9, 3, 4, 2, 1, 0],
        [9, 8, 7, 6, 5, 4, 3, 2, 0, 1],
    ]
    permutation = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
        [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
        [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
        [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
    ]

    checksum = 0
    for index, digit in enumerate(reversed(digits)):
        checksum = multiplication[checksum][
            permutation[index % 8][int(digit)]
        ]
    return checksum == 0


def find_matches(text: str) -> list[Match]:
    matches: list[Match] = []

    for regex_match in AADHAAR_PATTERN.finditer(text):
        raw = regex_match.group(0)
        digits = re.sub(r"[^\d]", "", raw)
        if len(digits) == 12:
            confidence = 0.99 if _aadhaar_checksum(digits) else 0.93
            matches.append(Match("aadhaar", regex_match.start(), regex_match.end(), confidence))

    for regex_match in PAN_PATTERN.finditer(text):
        matches.append(Match("pan", regex_match.start(), regex_match.end(), 0.98))

    for regex_match in UPI_PATTERN.finditer(text):
        matches.append(Match("upi", regex_match.start(), regex_match.end(), 0.97))

    for regex_match in PHONE_PATTERN.finditer(text):
        matches.append(Match("phone", regex_match.start(), regex_match.end(), 0.98))

    matches.sort(key=lambda match: (match.start, -(match.end - match.start)))
    merged: list[Match] = []
    for match in matches:
        if merged and match.start < merged[-1].end:
            previous = merged[-1]
            if match.end > previous.end:
                merged[-1] = Match(
                    previous.entity,
                    previous.start,
                    match.end,
                    max(previous.confidence, match.confidence),
                )
        else:
            merged.append(match)
    return merged


def apply_redaction(
    text: str,
    matches: list[Match],
    policy: str,
    replacement: str,
) -> tuple[str, str]:
    if not matches:
        return text, "allow"

    if policy == "block":
        return text, "block"

    if policy == "allow":
        return text, "allow"

    safe_parts: list[str] = []
    cursor = 0
    for match in matches:
        safe_parts.append(text[cursor:match.start])
        safe_parts.append(replacement)
        cursor = match.end
    safe_parts.append(text[cursor:])
    return "".join(safe_parts), "redact"
