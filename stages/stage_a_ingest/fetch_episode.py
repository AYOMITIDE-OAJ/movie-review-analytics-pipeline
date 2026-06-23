"""Fetch episode artefacts from blob storage and parse metadata."""

from __future__ import annotations

from typing import Any

from mock_client import get_client


def fetch_episode(episode_input: dict[str, Any]) -> dict[str, Any]:
    client = get_client()
    blob = client.blob_fetch(episode_input["blob_key"])

    return {
        "episode_id": episode_input["episode_id"],
        "blob": blob,
        "raw_metadata": episode_input.get("raw_metadata", {}),
        "duration_s": episode_input["duration_s"],
    }
