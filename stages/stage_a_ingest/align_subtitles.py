"""Align transcript segments with subtitle cues."""

from __future__ import annotations

from typing import Any


def align_subtitles(transcript_bundle: dict[str, Any], episode: dict[str, Any]) -> dict[str, Any]:
    segments = transcript_bundle["transcript"]["segments"]
    aligned = [{**seg, "subtitle_index": i} for i, seg in enumerate(segments)]
    return {"aligned_segments": aligned}
