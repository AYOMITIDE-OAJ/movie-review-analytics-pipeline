"""Top-level pipeline orchestrator.

Runs the six stages in order; each stage's output feeds the next.  Everything
runs in-process and serially.
"""

from __future__ import annotations

from typing import Any

from stages.common import frame_signature, transcript_signature
from stages.concurrency import gather
from stages.stage_a_ingest import (
    align_subtitles,
    extract_frames,
    fetch_episode,
    partition_episode,
    transcribe_audio,
)
from stages.stage_b_foundational import (
    detect_explicit_content,
    detect_face_tracks,
    detect_logos,
    detect_text_on_screen,
    extract_runtime,
    summarise_episode,
)
from stages.stage_c_scene import (
    attach_scene_transcripts,
    cluster_shots_to_scenes,
    dedupe_scenes,
)
from stages.stage_d_thinking import (
    extract_dialogue_repetition,
    score_creative_thinking,
    score_critical_thinking,
    score_fantastical_intensity,
    score_focus_cues,
    score_memory_demand,
)
from stages.stage_e_scoring import (
    aggregate_audience,
    aggregate_craft,
    aggregate_plot,
    score_age_appropriateness,
    score_character_arc,
    score_cinematography,
    score_demographic_fit,
    score_dialogue_quality,
    score_editing,
    score_emotional_impact,
    score_lighting,
    score_pacing,
    score_plot_coherence,
    score_quotability,
    score_rewatch_value,
    score_sound_design,
    score_soundtrack_mood,
    score_subtext,
    score_themes,
)
from stages.stage_f_aggregation import (
    combine_domain_scores,
    compute_overall_rating,
    emit_review_payload,
)


def run_pipeline(episode_input: dict[str, Any]) -> dict[str, Any]:
    # --- Stage A: ingest ---------------------------------------------------
    fetch = fetch_episode(episode_input)

    def _frames_branch():
        frames = extract_frames(fetch)
        return frames, partition_episode(fetch, frames)

    def _transcribe_branch():
        transcribe = transcribe_audio(fetch)
        return transcribe, align_subtitles(transcribe, fetch)

    (frames, partition), (transcribe, align) = gather([_frames_branch, _transcribe_branch])
    stage_a = {
        "fetch": fetch,
        "frames": frames,
        "transcribe": transcribe,
        "align": align,
        "partition": partition,
    }

    # --- Stage B: foundational analysis ------------------------------------
    runtime, explicit, summary, logos, on_screen_text, faces = gather([
        lambda: extract_runtime(stage_a),
        lambda: detect_explicit_content(stage_a),
        lambda: summarise_episode(stage_a),
        lambda: detect_logos(stage_a),
        lambda: detect_text_on_screen(stage_a),
        lambda: detect_face_tracks(stage_a),
    ])
    stage_b = {
        "summary": summary,
        "faces": faces,
        "explicit": explicit,
        "logos": logos,
        "on_screen_text": on_screen_text,
    }

    # --- Stage C: scene/shot -----------------------------------------------
    clustered = cluster_shots_to_scenes(stage_a, stage_b)
    attached = attach_scene_transcripts(clustered, stage_a)
    deduped = dedupe_scenes(attached)
    stage_c = {"scenes": deduped["scenes"]}

    # --- Stage D: thinking/connection --------------------------------------
    repetition, focus, fantastical, creative, memory, critical = gather([
        lambda: extract_dialogue_repetition(stage_a),
        lambda: score_focus_cues(stage_c, stage_a),
        lambda: score_fantastical_intensity(stage_b),
        lambda: score_creative_thinking(stage_c),
        lambda: score_memory_demand(stage_c),
        lambda: score_critical_thinking(stage_c),
    ])
    thinking = {**repetition, **focus, **creative, **memory, **critical}

    # --- Stage E: domain scoring -------------------------------------------
    content = {
        "episode_id": fetch["episode_id"],
        "duration_s": fetch["duration_s"],
        "n_scenes": len(stage_c["scenes"]),
        "n_shots": len(frames["shots"]),
        "n_segments": len(align["aligned_segments"]),
        "transcript_signature": transcript_signature(transcribe["transcript"]),
        "frame_signature": frame_signature(frames),
        "summary": summary["summary"],
        "fantastical_intensity": fantastical["fantastical_intensity"],
        "face_track_ids": faces["face_track_ids"],
        "explicit_flag": explicit["explicit_flag"],
    }

    (
        plot_coherence, pacing, dialogue_quality, character_arc, subtext, themes,
        cinematography, editing, sound_design, lighting, soundtrack_mood,
        emotional_impact, rewatch_value, age_appropriateness, quotability, demographic_fit,
    ) = gather([
        lambda: score_plot_coherence(content),
        lambda: score_pacing(content),
        lambda: score_dialogue_quality(content),
        lambda: score_character_arc(content),
        lambda: score_subtext(content),
        lambda: score_themes(content),
        lambda: score_cinematography(content),
        lambda: score_editing(content),
        lambda: score_sound_design(content),
        lambda: score_lighting(content),
        lambda: score_soundtrack_mood(content),
        lambda: score_emotional_impact(content),
        lambda: score_rewatch_value(content),
        lambda: score_age_appropriateness(content),
        lambda: score_quotability(content),
        lambda: score_demographic_fit(content),
    ])

    plot_parts = {
        **plot_coherence,
        **pacing,
        **dialogue_quality,
        **character_arc,
        **subtext,
    }
    plot_agg = aggregate_plot(plot_parts)

    craft_parts = {
        **cinematography,
        **editing,
        **sound_design,
        **lighting,
        **soundtrack_mood,
    }
    craft_agg = aggregate_craft(craft_parts)

    audience_parts = {
        **emotional_impact,
        **rewatch_value,
        **age_appropriateness,
        **quotability,
        **demographic_fit,
    }
    audience_agg = aggregate_audience(audience_parts)

    # --- Stage F: aggregation ----------------------------------------------
    extras = {
        "soundtrack_mood": craft_parts.get("soundtrack_mood"),
        "theme_tags": themes["theme_tags"],
        "demographic_fit": audience_parts.get("demographic_fit"),
        "logos": logos["detected_logos_v1"],
        "on_screen_text": on_screen_text["extracted_on_screen_text_v2"],
        "face_tracks": faces["face_track_ids"],
        "fantastical_intensity": fantastical["fantastical_intensity"],
        "runtime_minutes": runtime["runtime_minutes"],
    }
    combined = combine_domain_scores(
        stage_a, stage_c, thinking, plot_agg, craft_agg, audience_agg, extras
    )
    rating = compute_overall_rating(combined)
    payload = emit_review_payload(combined, rating)
    return payload
