"""Extract the episode runtime in minutes from the raw metadata blob."""

from __future__ import annotations

from typing import Any


def extract_runtime(stage_a: dict[str, Any]) -> dict[str, Any]:
    raw_metadata = stage_a["fetch"]["raw_metadata"]
    return {"runtime_minutes": raw_metadata.get("runtime_minutes")}
