"""
A2A Agent Server with LAR-1 Semantic Routing

Minimal A2A-compatible agent that:
  - Accepts messages with application/lar+json parts
  - Routes requests via LiteLLM LAR1RoutingStrategy
  - Returns model selection info

Usage:
    python a2a_server.py
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("a2a-lar1")

app = FastAPI(title="A2A LAR-1 Agent", version="0.1.0")


# ── A2A Message Types ──────────────────────────────────────────────


class MessagePart(BaseModel):
    type: str
    data: dict[str, Any] | None = None
    text: str | None = None


class AgentMessage(BaseModel):
    role: str  # "user" | "agent"
    parts: list[MessagePart]


class TaskSendRequest(BaseModel):
    id: str
    message: AgentMessage


class TaskSendResponse(BaseModel):
    id: str
    status: str
    result: dict[str, Any] | None = None


# ── LAR-1 Metadata Handling ────────────────────────────────────────


LAR1_TYPES = {"application/lar+json"}


def extract_lar1(message: AgentMessage) -> dict[str, Any] | None:
    """Extract LAR-1 metadata from the first matching message part."""
    for part in message.parts:
        if part.type in LAR1_TYPES and part.data:
            return part.data
    return None


def route_by_lar1(model_name: str, lar1: dict[str, Any]) -> dict[str, Any]:
    """
    Route a request using LiteLLM's LAR1 routing strategy.
    Falls back to local classification if LiteLLM is unavailable.
    """
    confidence = lar1.get("confidence", 0.5)
    evidence = lar1.get("evidence", [])
    time_dim = lar1.get("time", "NOW")

    target = classify(confidence, evidence, time_dim)

    logger.info(
        f"[LAR-1] confidence={confidence}, evidence={evidence}, "
        f"time={time_dim} -> {target}"
    )

    return {
        "model_name": model_name,
        "target_type": target,
        "confidence": confidence,
        "evidence": evidence,
        "time": time_dim,
    }


DEFAULT_THRESHOLDS = {"low": 0.3, "medium": 0.5, "high": 0.7}


def classify(confidence: float, evidence: list[str], time_dim: str) -> str:
    """Local LAR-1 classification (same logic as LAR1RoutingStrategy)."""
    if "UNVERIFIED" in evidence:
        return "cloud-smart"

    if time_dim == "MEM":
        return "cloud-fast"

    t = DEFAULT_THRESHOLDS
    if confidence < t["low"]:
        return "cloud-smart"
    if confidence < t["medium"]:
        return "cloud-fast"
    if confidence < t["high"]:
        return "local"
    return "deep"


# ── A2A Endpoints ──────────────────────────────────────────────────


@app.get("/.well-known/agent-card")
async def agent_card():
    """A2A Agent Card — capability discovery."""
    return {
        "name": "LAR-1 Demo Agent",
        "version": "0.1.0",
        "capabilities": {
            "lar1-routing": {
                "description": "Routes requests by LAR-1 confidence/evidence/time",
                "thresholds": DEFAULT_THRESHOLDS,
                "model_zones": ["cloud-smart", "cloud-fast", "local", "deep"],
            }
        },
        "message_types": ["application/lar+json"],
        "endpoints": {
            "task_send": "POST /tasks/send",
        },
    }


@app.post("/tasks/send", response_model=TaskSendResponse)
async def task_send(request: TaskSendRequest):
    """Receive an A2A task with an optional LAR-1 semantic part."""
    message = request.message
    lar1 = extract_lar1(message)

    if not lar1:
        logger.info(f"Task {request.id}: No LAR-1 metadata — using defaults")
        lar1 = {"confidence": 0.5, "evidence": [], "time": "NOW"}

    routing = route_by_lar1("agent-router", lar1)

    # Build response content
    content = (
        f"Routed to {routing['target_type']} "
        f"(confidence={routing['confidence']})"
    )

    return TaskSendResponse(
        id=request.id,
        status="completed",
        result={
            "routing": routing,
            "response": {
                "role": "agent",
                "parts": [
                    {
                        "type": "text",
                        "text": content,
                    },
                    {
                        "type": "application/lar+json",
                        "data": {
                            "act": "INF",
                            "time": routing["time"],
                            "mind": "REF",
                            "confidence": routing["confidence"],
                            "evidence": routing["evidence"],
                        },
                    },
                ],
            },
        },
    )


if __name__ == "__main__":
    port = int(os.environ.get("A2A_PORT", 5000))
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")