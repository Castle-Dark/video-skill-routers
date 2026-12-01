#!/usr/bin/env python3
"""Strict, read-only validation for the video production contract."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from contract_checks import registry_for, validate_v11

ID_RE = re.compile(r"^[A-Z]+-[A-Za-z0-9][A-Za-z0-9._-]*$")
TOKEN = r"(?<![A-Za-z0-9_-]){id}(?![A-Za-z0-9_-])"
REQUIRED_PLAN = {
    "contract_version", "generation_mode", "route", "provider", "image_workflow",
    "video_workflow", "provider_reference", "workflow_id", "workflow_config_hash",
    "prompt_dialect", "prompt_language",
    "duration_policy", "aspect_ratio", "frame_mode", "validation_shot",
    "references_policy", "audio_policy", "postprocess", "status",
}
REQUIRED_SHOT = {
    "shot_id", "motion_id", "duration_seconds", "duration_source", "prompt_source",
    "video_prompt", "reference_bindings", "start_state", "end_state", "audio_status",
    "audio_bindings", "validation_status", "production_status",
}
VALID_PLAN_STATUSES = {"draft", "approved", "validation_passed", "blocked"}
VALIDATION_STATUSES = {"pending", "passed", "blocked"}
PRODUCTION_STATUSES = {"unprepared", "prepared", "confirmed", "submitted", "complete", "failed"}
TRANSITION_KEYS = {
    "mode", "bridge_action", "intermediate_beats", "camera_continuity",
    "environment_continuity", "last_frame_lock", "end_hold_seconds", "end_hold_source",
}
AUDIO_MODES = {"none", "tts", "uploaded_reference", "generated", "uploaded", "model_generated"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".avif"}
VIDEO_SUFFIXES = {".mp4", ".mov", ".webm", ".mkv"}
AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _heading_section(path: Path, entry_id: str) -> tuple[str, str] | None:
    lines = path.read_text(encoding="utf-8").splitlines()
    wanted = re.compile(TOKEN.format(id=re.escape(entry_id)))
    for index, line in enumerate(lines):
        match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if not match or not wanted.search(match.group(2)):
            continue
        level = len(match.group(1))
        end = len(lines)
        for next_index in range(index + 1, len(lines)):
            next_match = re.match(r"^(#{1,6})\s+", lines[next_index])
            if next_match and len(next_match.group(1)) <= level:
                end = next_index
                break
        return line, "\n".join(lines[index + 1:end])
    return None


def _source_section(project: Path, source: Any, errors: list[str], label: str) -> tuple[Path, str, str] | None:
    if not _text(source) or ":" not in source:
        errors.append(f"{label}: source must be 'relative/path:ID'")
        return None
    relative, entry_id = source.rsplit(":", 1)
    if not _text(entry_id) or not ID_RE.match(entry_id):
        errors.append(f"{label}: source ID is empty or invalid")
        return None
    source_path = Path(relative)
    if source_path.is_absolute() or ".." in source_path.parts:
        errors.append(f"{label}: unsafe source path {relative}")
        return None
    path = _safe_project_path(project, relative, errors, label)
    if path is None:
        return None
    if not path.is_file():
        errors.append(f"{label}: missing source file {relative}")
        return None
    section = _heading_section(path, entry_id)
    if section is None:
        errors.append(f"{label}: exact entry {entry_id} not found in {relative}")
        return None
    return path, entry_id, section[1]


def _safe_project_path(project: Path, value: Any, errors: list[str], label: str) -> Path | None:
    if not _text(value):
        errors.append(f"{label}: path must be a non-empty string")
        return None
    candidate = Path(value.replace("\\", "/"))
    if candidate.is_absolute() or ".." in candidate.parts:
        errors.append(f"{label}: unsafe project path")
        return None
    resolved = (project / candidate).resolve()
    root = project.resolve()
    if root not in resolved.parents and resolved != root:
        errors.append(f"{label}: path escapes project")
        return None
    return resolved


def _prompt_body(path: Path, entry_id: str) -> str | None:
    section = _heading_section(path, entry_id)
    if section is None:
        return None
    lines = section[1].splitlines()
    marker = next((i for i, line in enumerate(lines) if "可复制提示词" in line or "可复制视频提示词" in line), None)
    if marker is None:
        return None
    following = lines[marker + 1:]
    end = next((i for i, line in enumerate(following) if re.match(r"^#{1,3}\s", line)), len(following))
    body = [line[1:].lstrip() if line.startswith(">") else line.strip() for line in following[:end]]
    return "\n".join(line for line in body if line)


def _source_duration(section: str) -> int | None:
    match = re.search(r"(?:时长|duration(?:_seconds)?)\s*(?:[:：=|]\s*)?(\d+)\s*(?:秒|s)?", section, re.I)
    return int(match.group(1)) if match else None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _check_audio_policy(policy: Any, errors: list[str]) -> None:
    if not isinstance(policy, dict):
        errors.append("workflow_plan: audio_policy must be an object")
        return
    for key in ("dialogue", "soundscape", "music", "loudness_target"):
        if key not in policy or not _text(policy[key]):
            errors.append(f"workflow_plan.audio_policy: missing {key}")
    for key in ("dialogue", "soundscape", "music"):
        if _text(policy.get(key)) and policy[key] not in AUDIO_MODES:
            errors.append(f"workflow_plan.audio_policy.{key}: invalid value")


def validate(project: Path, document: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    plan = document.get("workflow_plan")
    shots = document.get("shot_manifest")
    if not isinstance(plan, dict):
        errors.append("workflow_plan: missing object")
        plan = {}
    errors.extend(f"workflow_plan: missing {key}" for key in sorted(REQUIRED_PLAN - set(plan)))
    if plan.get("contract_version") not in {"1.0", "1.1"}:
        errors.append("workflow_plan: contract_version must be 1.0 or 1.1")
    if plan.get("status") not in VALID_PLAN_STATUSES:
        errors.append("workflow_plan: status is invalid")
    elif plan.get("status") in {"draft", "blocked"}:
        errors.append("workflow_plan: status must be approved or validation_passed for production")
    if plan.get("generation_mode") not in {"text_to_video", "image_to_video"}:
        errors.append("workflow_plan: generation_mode is invalid")
    try:
        registered = registry_for(project, document)["tools"].get(plan.get("route"))
        if not registered or "video" not in registered["modalities"]:
            errors.append("workflow_plan: route is unregistered or does not support video")
        elif registered["provider"] != plan.get("provider"):
            errors.append("workflow_plan: provider does not match registered route")
    except (OSError, ValueError, TypeError) as exc:
        errors.append(f"tool_registry: {exc}")
    for key in ("image_workflow", "video_workflow", "provider_reference", "workflow_id", "workflow_config_hash", "prompt_dialect", "prompt_language", "aspect_ratio", "validation_shot", "references_policy", "postprocess"):
        if not _text(plan.get(key)):
            errors.append(f"workflow_plan: {key} must be a non-empty string")
    policy = plan.get("duration_policy")
    if not isinstance(policy, dict) or policy.get("source_of_truth") != "分镜.md":
        errors.append("workflow_plan: duration_policy.source_of_truth must be 分镜.md")
    if plan.get("frame_mode") not in {"text_only", "single_reference", "multi_reference", "first_to_last", "reference_video"}:
        errors.append("workflow_plan: frame_mode is invalid")
    _check_audio_policy(plan.get("audio_policy"), errors)
    if not isinstance(shots, list) or not shots:
        errors.append("shot_manifest: must be a non-empty list")
        shots = []

    seen: set[str] = set()
    for index, shot in enumerate(shots, 1):
        prefix = f"shot_manifest[{index}]"
        if not isinstance(shot, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        errors.extend(f"{prefix}: missing {key}" for key in sorted(REQUIRED_SHOT - set(shot)))
        shot_id = shot.get("shot_id")
        if not _text(shot_id) or not ID_RE.match(shot_id):
            errors.append(f"{prefix}: invalid shot_id")
        elif shot_id in seen:
            errors.append(f"{prefix}: duplicate shot_id {shot_id}")
        else:
            seen.add(shot_id)
        motion_id = shot.get("motion_id")
        if not _text(motion_id) or not motion_id.startswith("MOTION-"):
            errors.append(f"{prefix}: motion_id must start with MOTION-")
        duration = shot.get("duration_seconds")
        if not isinstance(duration, int) or isinstance(duration, bool) or duration <= 0:
            errors.append(f"{prefix}: duration_seconds must be a positive integer")
        if plan.get("contract_version") == "1.0" and isinstance(duration, int) and isinstance(policy, dict):
            minimum = policy.get("model_min_seconds")
            maximum = policy.get("model_max_seconds")
            if isinstance(minimum, int) and duration < minimum:
                errors.append(f"{prefix}: duration is below model minimum {minimum}")
            if isinstance(maximum, int) and duration > maximum:
                errors.append(f"{prefix}: duration exceeds model maximum {maximum}")
        duration_source = _source_section(project, shot.get("duration_source"), errors, f"{prefix}.duration_source")
        if duration_source:
            _, duration_entry, duration_text = duration_source
            if duration_entry != shot_id:
                errors.append(f"{prefix}: duration_source ID {duration_entry} != shot_id {shot_id}")
            source_duration = _source_duration(duration_text)
            if source_duration is None:
                errors.append(f"{prefix}: duration_source has no readable duration")
            elif source_duration != duration:
                errors.append(f"{prefix}: duration {duration} != source duration {source_duration}")
        prompt_section = _source_section(project, shot.get("prompt_source"), errors, f"{prefix}.prompt_source")
        prompt_entry = prompt_section[1] if prompt_section else None
        if prompt_entry and prompt_entry != motion_id:
            errors.append(f"{prefix}: prompt_source ID {prompt_entry} != motion_id {motion_id}")
        if prompt_section and not re.search(TOKEN.format(id=re.escape(shot_id)), prompt_section[2]):
            errors.append(f"{prefix}: prompt source {motion_id} is not linked to {shot_id}")
        if not _text(shot.get("video_prompt")):
            errors.append(f"{prefix}: video_prompt is empty")
        if shot.get("per_second_state_grid") not in (None, "", "none"):
            from contract_checks import validate_state_grid
            validate_state_grid(project, shot, errors)
        if shot.get("validation_status") not in VALIDATION_STATUSES:
            errors.append(f"{prefix}: invalid validation_status")
        if shot.get("production_status") not in PRODUCTION_STATUSES:
            errors.append(f"{prefix}: invalid production_status")
        if plan.get("contract_version") == "1.0" and shot.get("production_status") in {"submitted", "complete"}:
            errors.append(f"{prefix}: already {shot['production_status']}; create a new version before compiling")
        if shot.get("audio_status") not in {"none", "pending", "bound", "mixed", "model_generated", "external_job_required"}:
            errors.append(f"{prefix}: invalid audio_status")
        audio_policy = {**plan.get("audio_policy", {}), **shot.get("audio_policy", {})}
        audio_active = isinstance(audio_policy, dict) and any(audio_policy.get(k) != "none" for k in ("dialogue", "soundscape", "music"))
        audio_bindings = shot.get("audio_bindings")
        if not isinstance(audio_bindings, list):
            errors.append(f"{prefix}: audio_bindings must be a list")
            audio_bindings = []
        if audio_active and (not audio_bindings or shot.get("audio_status") == "none"):
            errors.append(f"{prefix}: active audio_policy requires audio_bindings and non-none audio_status")
        for audio_index, binding in enumerate(audio_bindings, 1):
            if not isinstance(binding, dict) or not all(_text(binding.get(k)) for k in ("source", "timecode", "sync_status")):
                errors.append(f"{prefix}.audio_bindings[{audio_index}]: source, timecode and sync_status are required")
        refs = shot.get("reference_bindings")
        if not isinstance(refs, list):
            errors.append(f"{prefix}: reference_bindings must be a list")
            refs = []
        slots: list[int] = []
        for ref_index, ref in enumerate(refs, 1):
            rp = f"{prefix}.reference_bindings[{ref_index}]"
            if not isinstance(ref, dict):
                errors.append(f"{rp}: must be an object")
                continue
            required_ref = ("slot", "name", "path", "role", "purpose", "controls", "must_not_control", "review_status")
            for key in required_ref:
                if key not in ref or (key != "slot" and not _text(ref.get(key))):
                    errors.append(f"{rp}: missing or invalid {key}")
            slot = ref.get("slot")
            if not isinstance(slot, int) or isinstance(slot, bool) or slot <= 0:
                errors.append(f"{rp}.slot: must be a positive integer")
            else:
                slots.append(slot)
            name = ref.get("name")
            if not _text(name) or not name.startswith("REF-"):
                errors.append(f"{rp}: name must be a REF-*")
            if ref.get("review_status") not in {"approved", "passed"}:
                errors.append(f"{rp}: review_status must be approved or passed")
            path_value = ref.get("path")
            path = _safe_project_path(project, path_value, errors, rp + ".path")
            if path is not None:
                exists = path.is_file()
                if not exists:
                    errors.append(f"{rp}: missing reference file {path_value}")
                role = ref.get("role")
                suffixes = AUDIO_SUFFIXES if role == "reference_audio" else VIDEO_SUFFIXES if role == "reference_video" else IMAGE_SUFFIXES
                if exists and path.suffix.lower() not in suffixes:
                    errors.append(f"{rp}: file type does not match role {role}")
                if exists and _text(ref.get("sha256")) and ref["sha256"].lower() != _sha256(path):
                    errors.append(f"{rp}: sha256 does not match current file")
        if slots and slots != list(range(1, len(slots) + 1)):
            errors.append(f"{prefix}: reference slots must be continuous from 1")
        generation_mode = plan.get("generation_mode")
        frame_mode = plan.get("frame_mode")
        if generation_mode == "image_to_video" and not any(r.get("role") not in {"reference_audio"} for r in refs if isinstance(r, dict)):
            errors.append(f"{prefix}: image_to_video requires at least one REF-* binding")
        if generation_mode == "text_to_video" and frame_mode == "text_only" and refs:
            warnings.append(f"{prefix}: text_to_video has reference bindings; confirm conditioning is intentional")
        has_first = sum(isinstance(r, dict) and r.get("role") == "first_frame" for r in refs)
        has_last = sum(isinstance(r, dict) and r.get("role") == "last_frame" for r in refs)
        if frame_mode == "first_to_last" or (has_first and has_last):
            transition = shot.get("transition_plan")
            if not isinstance(transition, dict):
                errors.append(f"{prefix}: transition_plan required for first_to_last")
            else:
                for key in TRANSITION_KEYS:
                    if key not in transition or transition[key] in (None, "", []):
                        errors.append(f"{prefix}.transition_plan: missing {key}")
            if has_first != 1 or has_last != 1:
                errors.append(f"{prefix}: first_to_last requires exactly one first_frame and one last_frame")
        if frame_mode != "first_to_last" and has_last:
            errors.append(f"{prefix}: last_frame input requires first_to_last mode")
        if has_first > 1 or has_last > 1:
            errors.append(f"{prefix}: only one first_frame and one last_frame are allowed")
        if frame_mode != "first_to_last" and shot.get("transition_plan") not in (None, {}):
            warnings.append(f"{prefix}: transition_plan is present outside first_to_last")
        if not _text(shot.get("start_state")) or not _text(shot.get("end_state")):
            errors.append(f"{prefix}: start_state and end_state must be non-empty strings")
        if prompt_section and _text(shot.get("video_prompt")):
            extracted = _prompt_body(prompt_section[0], prompt_entry)
            if extracted is None:
                errors.append(f"{prefix}: could not extract 可复制提示词 for {prompt_entry}")
            elif "\n".join(shot["video_prompt"].split()) != "\n".join(extracted.split()):
                errors.append(f"{prefix}: video_prompt does not match {shot['prompt_source']}")
    if plan.get("contract_version") == "1.1" and not errors:
        try:
            validate_v11(project, document, errors)
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            errors.append(f"contract 1.1: malformed or unreadable data: {exc}")
    return {"status": "pass" if not errors else "blocked", "errors": errors, "warnings": warnings, "shots_checked": len(shots)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate an ai-video-router contract document")
    parser.add_argument("project", type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        document = json.loads(args.manifest.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise ValueError("manifest root must be an object")
        result = validate(args.project.resolve(), document)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(json.dumps({"status": "blocked", "errors": [str(exc)], "warnings": []}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
