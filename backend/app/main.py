"""Vision Humanity AI backend — mock-first integration boundary.

This service deliberately does not connect to JAVIS OS yet. It exposes a small,
allow-listed API and returns mock results until a separately reviewed adapter is added.
"""
from __future__ import annotations

import hmac
import json
import os
import time
import uuid
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

app = FastAPI(
    title="Vision Humanity AI API",
    version="0.1.0",
    description="Mock-first API boundary for future private JAVIS OS integration.",
)

Capability = Literal["translator", "general_decoder", "nature_research"]
TASKS: dict[str, dict[str, Any]] = {}
MAX_INPUT_BYTES = 16_384


class TaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    capability: Capability
    input: dict[str, Any] = Field(..., min_length=1)

    @field_validator("input")
    @classmethod
    def input_must_be_small_json(cls, value: dict[str, Any]) -> dict[str, Any]:
        try:
            encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ValueError("input must contain JSON-compatible values") from exc
        if len(encoded) > MAX_INPUT_BYTES:
            raise ValueError(f"input must be {MAX_INPUT_BYTES} bytes or smaller")
        return value


def require_api_key(x_vha_api_key: str | None = Header(default=None)) -> None:
    expected = os.getenv("VHA_API_KEY", "")
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Backend authentication is not configured.",
        )
    if not x_vha_api_key or not hmac.compare_digest(x_vha_api_key, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key.")


@app.get("/health")
def health() -> dict[str, str]:
    """Public liveness endpoint; intentionally reveals no internal addresses or secrets."""
    return {"status": "ok", "service": "vision-humanity-ai", "integration": "mock"}


@app.get("/api/integrations/javis/health")
def javis_health() -> dict[str, str]:
    """Mock integration status. No JAVIS network call is made in this phase."""
    return {"configured": "false", "connected": "false", "mode": "mock"}


@app.post("/api/ai/tasks", status_code=status.HTTP_202_ACCEPTED)
def create_task(
    payload: TaskRequest,
    _: None = Depends(require_api_key),
) -> dict[str, str]:
    request_id = str(uuid.uuid4())
    task_id = str(uuid.uuid4())
    TASKS[task_id] = {
        "task_id": task_id,
        "request_id": request_id,
        "capability": payload.capability,
        "status": "succeeded",
        "result": {
            "mode": "mock",
            "message": "Mock adapter received the request. No external AI or JAVIS service was called.",
            "capability": payload.capability,
        },
        "created_at": int(time.time()),
    }
    return {"task_id": task_id, "request_id": request_id, "status": "succeeded"}


@app.get("/api/ai/tasks/{task_id}")
def get_task(task_id: str, _: None = Depends(require_api_key)) -> dict[str, Any]:
    task = TASKS.get(task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
    return task
