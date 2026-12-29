from __future__ import annotations

import json
import hashlib
from pathlib import Path
from typing import Any

from app.reviewed_cases import build_reviewed_cases


def _split_for(sample_id: str) -> str:
    bucket = hashlib.sha256(sample_id.encode()).digest()[0] % 10
    if bucket < 6:
        return "test"
    if bucket < 8:
        return "calibration"
    return "stress"


def build_dataset() -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    upi_suffixes = ["okaxis", "ybl", "okhdfcbank", "paytm", "oksbi"]
    for index in range(250):
        aadhaar_head = f"{2 + index % 8}{index:03d}"
        aadhaar_formats = [
            f"{aadhaar_head}56789012",
            f"{aadhaar_head} 5678 9012",
            f"{aadhaar_head}-5678-9012",
            f"{aadhaar_head} 5678 9012",
        ]
        pan = f"{chr(65 + index % 26)}BCDE{index:04d}F"
        pan_formats = [pan, pan.lower(), pan, pan]
        upi = f"user{index:04d}@{upi_suffixes[index % len(upi_suffixes)]}"
        upi_formats = [
            upi,
            f"user.name{index:03d}@{upi_suffixes[index % len(upi_suffixes)]}",
            upi.upper(),
            upi,
        ]
        phone_digits = f"{6 + index % 4}{index:09d}"
        phone_formats = [
            phone_digits,
            f"+91 {phone_digits[:5]} {phone_digits[5:]}",
            f"+91-{phone_digits[:5]}-{phone_digits[5:]}",
            f"0{phone_digits}",
        ]
        contexts = [
            "Mera {entity} {token} hai.",
            "KYC ke liye {entity} number {token} share karna.",
            "Please check {token}, customer ne bheja hai.",
            "Is text mein {entity}={token} diya hai.",
        ]
        examples = []
        for entity, token, alias, variants in [
            ("aadhaar", aadhaar_formats[index % 4], "aadhaar", aadhaar_formats),
            ("pan", pan_formats[index % 4], "PAN", pan_formats),
            ("upi", upi_formats[index % 4], "UPI ID", upi_formats),
            ("phone", phone_formats[index % 4], "phone", phone_formats),
        ]:
            examples.append(
                (entity, token, contexts[index % len(contexts)].format(entity=alias, token=token))
            )

        for entity, token, text in examples:
            start = text.index(token)
            samples.append(
                {
                    "id": f"{entity}-{index:04d}",
                    "text": text,
                    "entities": [{"entity": entity, "start": start, "end": start + len(token)}],
                    "tags": ["synthetic", "generated", "hinglish"],
                    "split": _split_for(f"{entity}-{index:04d}"),
                    "corpus": "generated",
                }
            )

    for index in range(250):
        clean_texts = [
            f"order id 1{index:011d} kal deliver hoga",
            f"meeting {index % 24:02d}:30 baje hai",
            "aaj mausam bahut achha hai, chai piyenge",
            f"ticket REF-{index:05d} close kar do",
            f"customer{index}@example.com par email bhejo",
            f"office extension 1{index:09d} dial karo",
            f"reference ABCDE{index:04d} is incomplete",
            "customer ko namaste keh kar help article bhejo",
        ]
        text = clean_texts[index % len(clean_texts)]
        samples.append(
            {
                "id": f"clean-{index:04d}",
                "text": text,
                "entities": [],
                "tags": ["synthetic", "generated", "negative"],
                "split": _split_for(f"clean-{index:04d}"),
                "corpus": "generated",
            }
        )
    return samples + build_reviewed_cases()


def main() -> None:
    output = Path("data/synthetic/v3.jsonl")
    output.parent.mkdir(parents=True, exist_ok=True)
    samples = build_dataset()
    with output.open("w", encoding="utf-8") as dataset_file:
        for sample in samples:
            dataset_file.write(json.dumps(sample, ensure_ascii=False) + "\n")
    print(f"Wrote {len(samples)} synthetic samples to {output}")


if __name__ == "__main__":
    main()
