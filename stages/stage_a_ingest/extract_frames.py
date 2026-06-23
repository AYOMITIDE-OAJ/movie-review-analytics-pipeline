"""Extract and analyse keyframes from each shot."""

from __future__ import annotations

from typing import Any

from mock_client import get_client
from stages.concurrency import gather


def extract_frames(episode: dict[str, Any]) -> dict[str, Any]:
    client = get_client()
    duration_s = episode["duration_s"]
    shots = client.vision_shot_detect(episode["episode_id"], duration_s)

    def analyse(shot: dict[str, Any]) -> dict[str, Any]:
        frame_ids = [f"{shot['shot_id']}_kf{i}" for i in range(3)]
        result = client.vision_frame_analyse(frame_ids)
        return {"shot": shot, "frames": result["frames"]}

    analysed_shots = gather([lambda shot=shot: analyse(shot) for shot in shots])

    return {"shots": analysed_shots}
