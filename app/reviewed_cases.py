from __future__ import annotations

from typing import Any


REVIEWED_CASES = [
    ("review-aadhaar-spaces", "mera aadhaar 2341 5678 9012 hai", "aadhaar", "2341 5678 9012"),
    ("review-aadhaar-hyphens", "ID: 2341-5678-9012 bhej do", "aadhaar", "2341-5678-9012"),
    ("review-pan-lowercase", "pan abcde1234f mila", "pan", "abcde1234f"),
    ("review-pan-context", "KYC ke liye PAN PQRST1234K check karo", "pan", "PQRST1234K"),
    ("review-upi-axis", "payment ravi.kumar@okaxis pe bhejo", "upi", "ravi.kumar@okaxis"),
    ("review-upi-ybl", "UPI id user_45@ybl hai", "upi", "user_45@ybl"),
    ("review-upi-paytm", "paytm ID phone123@paytm", "upi", "phone123@paytm"),
    ("review-phone-country", "call +91 98765 43210 par karo", "phone", "+91 98765 43210"),
    ("review-phone-dashes", "number +91-98765-43210 hai", "phone", "+91-98765-43210"),
    ("review-phone-local", "mera mobile 9876543210 hai", "phone", "9876543210"),
    ("review-clean-email", "email nishita@example.com bhejo", None, None),
    ("review-clean-company-email", "support team@company.in se reply karegi", None, None),
    ("review-clean-short-pan", "reference ABCDE1234FZ is not a PAN token", None, None),
    ("review-clean-incomplete-pan", "PAN ABCDE1234 is incomplete", None, None),
    ("review-clean-leading-one-id", "order id 123456789012 hai", None, None),
    ("review-clean-extension", "office extension 1234567890 dial karo", None, None),
    ("review-clean-date", "meeting 2026-12-30 ko hai", None, None),
    ("review-clean-normal-hinglish", "kal chai pe milte hain, address baad mein bhejunga", None, None),
    ("review-clean-email-with-upi-word", "UPI help ke liye help@company.com par email karo", None, None),
    ("review-clean-account", "bank reference 5432109876 ko note karo", None, None),
]


def build_reviewed_cases() -> list[dict[str, Any]]:
    cases = []
    seen_ids: set[str] = set()
    for case_id, text, entity, token in REVIEWED_CASES:
        if case_id in seen_ids:
            raise ValueError(f"Duplicate reviewed fixture id: {case_id}")
        seen_ids.add(case_id)
        entities = []
        if entity is not None and token is not None:
            start = text.index(token)
            entities.append(
                {"entity": entity, "start": start, "end": start + len(token)}
            )
        cases.append(
            {
                "id": case_id,
                "text": text,
                "entities": entities,
                "tags": ["synthetic", "reviewed"],
                "split": "test",
                "corpus": "reviewed",
            }
        )
    return cases
