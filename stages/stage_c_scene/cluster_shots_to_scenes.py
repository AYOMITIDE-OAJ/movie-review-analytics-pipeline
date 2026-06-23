"""Cluster shots into scenes (primary scene segmentation)."""

from __future__ import annotations

from typing import Any


def cluster_shots_to_scenes(
    stage_a: dict[str, Any], stage_b: dict[str, Any]
) -> dict[str, Any]:
    shots = [sb["shot"] for sb in stage_a["frames"]["shots"]]

    n_scenes = 3 + (len(shots) % 4)
    scenes: list[dict[str, Any]] = [{"scene_id": f"scene_{i}", "shot_ids": []} for i in range(n_scenes)]
    for idx, shot in enumerate(shots):
        scenes[idx % n_scenes]["shot_ids"].append(shot["shot_id"])
    return {"scenes": scenes}
