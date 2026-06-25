"""
A2A LAR-1 Demo Client

Sends requests with varying confidence levels to demonstrate routing.

Usage:
    python a2a_client.py
"""

from __future__ import annotations

import json
import time
import urllib.request
from typing import Any

SERVER_URL = "http://127.0.0.1:5000"


def send_request(
    confidence: float,
    evidence: list[str] | None = None,
    time_dim: str = "NOW",
    task_id: str | None = None,
) -> dict[str, Any]:
    """Send an A2A task with LAR-1 metadata."""
    if task_id is None:
        task_id = f"task-{int(time.time() * 1000)}"

    payload = {
        "id": task_id,
        "message": {
            "role": "user",
            "parts": [
                {
                    "type": "text",
                    "text": "Process this request",
                },
                {
                    "type": "application/lar+json",
                    "data": {
                        "act": "INF",
                        "time": time_dim,
                        "mind": "REF",
                        "confidence": confidence,
                        "evidence": evidence or [],
                    },
                },
            ],
        },
    }

    req = urllib.request.Request(
        f"{SERVER_URL}/tasks/send",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    """Demonstrate routing with four confidence levels."""
    scenarios = [
        ("Low confidence (0.2)", 0.2, [], "NOW", "→ cloud-smart"),
        ("Mid confidence (0.4)", 0.4, [], "NOW", "→ cloud-fast"),
        ("Good confidence (0.6)", 0.6, [], "NOW", "→ local"),
        ("High confidence (0.8)", 0.8, [], "NOW", "→ deep"),
        ("UNVERIFIED override", 0.9, ["UNVERIFIED"], "NOW", "→ cloud-smart"),
        ("MEM time override", 0.9, [], "MEM", "→ cloud-fast"),
    ]

    print("=" * 60)
    print("A2A + LAR-1 Routing Demo")
    print("=" * 60)

    for label, confidence, evidence, time_dim, expected in scenarios:
        print(f"\n▶ {label}")
        print(f"  confidence={confidence}, evidence={evidence}, time={time_dim}")
        print(f"  Expected: {expected}")

        try:
            response = send_request(confidence, evidence, time_dim)
            routing = response.get("result", {}).get("routing", {})

            actual_type = routing.get("target_type", "?")
            status = "✅" if actual_type in expected else "❌"
            print(f"  Result: {actual_type} {status}")

        except Exception as e:
            print(f"  Error: {e}")

    print("\n" + "=" * 60)
    print("Demo complete.")
    print("=" * 60)


if __name__ == "__main__":
    main()