#!/usr/bin/env python3
"""Flag possible model-text versus recorded-position direction mismatches.

This is deliberately a candidate finder, not an automatic error label. It
only flags a message when it names a hypothesis, uses falling language for it,
and the message payload records that hypothesis as numerically increasing (or
the reverse for rising language).

Usage:
    python3 tests/audit_multiagent_direction.py INPUT.json OUTPUT.json
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


FALLING = re.compile(r"\b(drop(?:ped|ping)?|decreas(?:e|ed|ing)|reduced?|lower(?:ed|ing)?)\b", re.I)
RISING = re.compile(r"\b(increas(?:e|ed|ing)|ris(?:e|es|ing)|up from)\b", re.I)


def direction_candidates(raw: dict) -> list[dict]:
    """Return conservative, review-required direction mismatches."""
    found = []
    for message in raw.get("messages", []):
        if not isinstance(message, dict):
            continue
        payload = message.get("payload") or {}
        current, previous = payload.get("position"), payload.get("old_position")
        text = message.get("message_content") or ""
        if not isinstance(current, dict) or not isinstance(previous, dict) or not text:
            continue
        lower = text.lower()
        for label, now in current.items():
            before = previous.get(label)
            if not isinstance(now, (int, float)) or not isinstance(before, (int, float)):
                continue
            # Require the hypothesis itself to be the subject of the direction
            # phrase. A long message can mention several labels, so merely
            # putting a direction word nearby creates false candidates.
            subject = r"(?:with\s+)?" + re.escape(str(label)) + r"(?:\s+likelihood)?\s+(?:has\s+)?"
            falling = bool(re.search(subject + FALLING.pattern, text, re.I))
            rising = bool(re.search(subject + RISING.pattern, text, re.I))
            if (falling and now > before) or (rising and now < before):
                found.append({
                    "trace_id": raw.get("trace", {}).get("trace_id"),
                    "message_id": message.get("message_id"),
                    "execution_id": message.get("sender_execution_id"),
                    "hypothesis": label,
                    "message_direction": "falling" if falling else "rising",
                    "recorded_old_position": before,
                    "recorded_position": now,
                    "message_excerpt": text,
                    "review_status": "CANDIDATE_REQUIRES_HUMAN_REVIEW",
                })
    return found


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("Usage: audit_multiagent_direction.py INPUT.json OUTPUT.json")
    raw = json.loads(Path(sys.argv[1]).read_text())
    Path(sys.argv[2]).write_text(json.dumps(direction_candidates(raw), indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
