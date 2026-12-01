"""Version 1.1 request units, evidence and capability checks (no generation)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import subprocess
from typing import Any

from tool_registry import digest, file_digest, load_registry


def project_path(project: Path, value: str) -> Path:
    path = Path(value.replace("\\", "/"))
    root = project.resolve()
    resolved = (root / path).resolve()
    if path.is_absolute() or ".." in path.parts or (resolved != root and root not in resolved.parents):
        raise ValueError("path escapes project")
    return resolved


def registry_for(project: Path, document: dict[str, Any]) -> dict[str, Any]:
    relative = document.get("tool_registry")
    return load_registry(project_path(project, relative) if relative else None)


def request_hash(project: Path, document: dict[str, Any]) -> str:
    """Stable across scope/status/evidence changes; changes on any creative input."""
    plan = {k: v for k, v in document["workflow_plan"].items() if k not in {"status", "validation_shot"}}
    shots = [{k: v for k, v in s.items() if k not in {"production_status", "validation_status", "audio_status"}} for s in document.get("shot_manifest", [])]
    units = document.get("generation_units", [])
    inputs = {}
    for entry in [*shots, *units]:
        for source in (entry.get("prompt_source"), entry.get("duration_source")):
            if source:
                path = source.rsplit(":", 1)[0]
                inputs[path] = file_digest(project_path(project, path))
        for ref in entry.get("reference_bindings", []):
            inputs[ref["path"]] = file_digest(project_path(project, ref["path"]))
    registry = registry_for(project, document)
    plugins = {k: {field:value for field,value in registry['prompt_plugins'].get(k, {}).items() if field != 'instruction_file'}
               for k in plan.get('prompt_plugins', [])}
    selected = {"tool": registry["tools"].get(plan.get("route")), "model": registry["models"].get(plan.get("model_key")), "plugins": plugins}
    return digest({"plan": plan, "shots": shots, "units": units, "inputs": inputs, "registry": selected})


def timestamp(value: Any) -> datetime:
    result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("timestamps must include timezone")
    return result


def media_info(path: Path) -> dict[str, Any]:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], capture_output=True, timeout=20)
    if result.returncode:
        raise ValueError("ffprobe could not read media")
    return json.loads(result.stdout)


def _ratio(value: str) -> float:
    a, b = value.split(":")
    a, b = int(a), int(b)
    if a <= 0 or b <= 0:
        raise ValueError("aspect ratios must be positive integers")
    return a / b


def _number(value: Any, positive: bool = False) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and (value > 0 if positive else value >= 0)


def validate_state_grid(project: Path, shot: dict[str, Any], errors: list[str]) -> None:
    grid = shot.get("per_second_state_grid")
    if isinstance(grid, str):
        from validate_video_contract import _source_section
        section = _source_section(project, grid, errors, f"{shot['shot_id']}.per_second_state_grid")
        text = section[2] if section else ""
        grid = [{"start": int(a), "end": int(b), "state": state.strip()} for a, b, state in re.findall(r"\[(\d+)-(\d+)(?:秒|s)\]\s*([^\n]+)", text)]
    expected = [(i, i + 1) for i in range(shot["duration_seconds"])]
    if not isinstance(grid, list) or [(c.get("start"), c.get("end")) for c in grid] != expected or any(not isinstance(c.get("state"), str) or not c["state"].strip() for c in grid):
        errors.append(f"{shot['shot_id']}: per_second_state_grid must continuously cover every second with observable state")


def validate_v11(project: Path, document: dict[str, Any], errors: list[str]) -> None:
    from validate_video_contract import _prompt_body, _source_section

    plan = document["workflow_plan"]
    registry = registry_for(project, document)
    tool = registry["tools"].get(plan.get("route"))
    if not tool:
        return
    if plan.get("execution_mode") not in tool["executors"]:
        errors.append("workflow_plan.execution_mode: unsupported by registered tool")
    if plan.get('execution_mode') == 'adapter' and not isinstance(plan.get('adapter_profile'), str):
        errors.append('workflow_plan.adapter_profile: selected adapter profile required')
    model = plan.get("model_id")
    if not isinstance(model, str) or not model.strip():
        errors.append("workflow_plan.model_id: explicit model is required")
    model_key = plan.get("model_key")
    if model_key:
        entry = registry["models"].get(model_key, {})
        if entry.get("tool") != plan.get("route") or entry.get("model_id") != model or entry.get("modality") != "video":
            errors.append("workflow_plan.model_key: does not match selected tool/model/modality")
    selection = plan.get("tool_selection", {})
    try:
        if selection.get("tool") != plan.get("route") or selection.get("model_id") != model:
            raise ValueError("tool/model mismatch")
        if timestamp(selection.get("confirmed_at")) > timestamp(selection.get("prompt_started_at")):
            raise ValueError("tool must be selected before prompts")
    except (ValueError, TypeError):
        errors.append("workflow_plan.tool_selection: select tool/model before creating prompts; record timezone-aware times")
    for plugin_id in plan.get("prompt_plugins", []):
        plugin = registry["prompt_plugins"].get(plugin_id)
        if not plugin or plugin["stage"] not in {"video", "both"} or not ({"*", plan["route"]} & set(plugin["tools"])):
            errors.append(f"prompt_plugins: incompatible or unregistered plugin {plugin_id}")

    source = plan.get("source_aspect_ratio", "")
    delivery = plan.get("delivery_aspect_ratio", "")
    try:
        _ratio(source)
        _ratio(delivery)
        if _ratio(plan.get("aspect_ratio", "")) != _ratio(source):
            errors.append("workflow_plan.aspect_ratio: must equal source_aspect_ratio")
        if _ratio(source) != _ratio(delivery) and plan.get("aspect_adaptation") not in {"crop", "pad", "extend"}:
            errors.append("workflow_plan.aspect_adaptation: crop/pad/extend required for different delivery ratio")
    except (ValueError, TypeError, AttributeError):
        errors.append("workflow_plan: valid source/delivery aspect ratios required")
    policy = plan.get("subtitle_policy")
    languages = plan.get("subtitle_languages")
    if policy not in {"none", "post_edit", "video_native"} or not isinstance(languages, list) or any(not isinstance(x, str) or not x for x in languages):
        errors.append("workflow_plan: explicit subtitle_policy and subtitle_languages required")
    elif policy == "none" and languages:
        errors.append("workflow_plan.subtitle_languages: must be empty when subtitles are none")
    elif policy != "none" and not languages:
        errors.append("workflow_plan.subtitle_languages: specify chosen languages")

    caps = plan.get("capabilities", {})
    if plan.get("timeline_policy") not in {"standard", "detailed"}:
        errors.append("workflow_plan.timeline_policy: standard or detailed required")
    if plan.get("frame_mode") not in caps.get("frame_modes", []):
        errors.append("workflow_plan.capabilities: selected frame_mode unsupported")
    if source not in caps.get("source_aspect_ratios", []):
        errors.append("workflow_plan.capabilities: source_aspect_ratio unsupported")
    maximum_refs = caps.get("max_references")
    if not isinstance(maximum_refs, int) or isinstance(maximum_refs, bool) or maximum_refs < 0 or not isinstance(caps.get("native_audio"), bool):
        errors.append("workflow_plan.capabilities: explicit max_references/native_audio required")
        maximum_refs = 0
    duration_policy = plan.get("duration_policy", {})
    minimum, maximum = duration_policy.get("model_min_seconds"), duration_policy.get("model_max_seconds")
    if not _number(minimum, True) or not _number(maximum, True) or minimum > maximum:
        errors.append("duration_policy: numeric model_min_seconds/model_max_seconds required")
        minimum, maximum = 1, 0

    shots = {s["shot_id"]: s for s in document.get("shot_manifest", []) if isinstance(s, dict) and isinstance(s.get("shot_id"), str)}
    for shot in shots.values():
        if plan.get("timeline_policy") == "detailed" and not shot.get("per_second_state_grid"):
            errors.append(f"{shot['shot_id']}: detailed timeline requires internal per_second_state_grid")
        if shot.get("audio_status") not in {"none", "pending", "bound", "mixed"}:
            errors.append(f"{shot['shot_id']}: audio source and audio_status must be separate")
        active = {k: v for k, v in {**plan.get("audio_policy", {}), **shot.get("audio_policy", {})}.items() if k in {"dialogue", "soundscape", "music"} and v != "none"}
        bindings = shot.get("audio_bindings", [])
        for track, expected_source in active.items():
            track_bindings = [b for b in bindings if b.get("track") == track]
            if len(track_bindings) != 1 or track_bindings[0].get("source") != expected_source:
                errors.append(f"{shot['shot_id']}.audio_bindings: exactly one matching source per active track {track}")
            if expected_source == "model_generated" and not caps.get("native_audio"):
                errors.append(f"{shot['shot_id']}.audio_bindings: native audio unsupported; select external source")
        if any(b.get("track") not in active for b in bindings):
            errors.append(f"{shot['shot_id']}.audio_bindings: inactive or unknown audio track")

    units = document.get("generation_units")
    if not isinstance(units, list) or not units:
        errors.append("generation_units: non-empty list required (single shot also uses a unit)")
        return
    seen_units, covered = set(), set()
    for unit in units:
        uid = unit.get("unit_id", "")
        if not re.fullmatch(r"GEN-[A-Za-z0-9][A-Za-z0-9._-]*", uid) or uid in seen_units:
            errors.append("generation_units: invalid or duplicate unit_id")
        seen_units.add(uid)
        duration = unit.get("duration_seconds")
        if not isinstance(duration, int) or isinstance(duration, bool) or not minimum <= duration <= maximum:
            errors.append(f"{uid}: duration outside model range")
        members = unit.get("members", [])
        if len(members) > 1 and caps.get("multi_shot") is not True:
            errors.append(f"{uid}: model does not support multi-shot generation")
        cursor, unit_shots = 0, set()
        for member in members:
            sid = member.get("shot_id")
            shot = shots.get(sid)
            if not shot or sid in unit_shots or sid in covered:
                errors.append(f"{uid}: unknown or duplicate member {sid}")
                continue
            unit_shots.add(sid)
            start, end = member.get("start_seconds"), member.get("end_seconds")
            if not _number(start) or not _number(end, True) or start != cursor or end - start != shot.get("duration_seconds"):
                errors.append(f"{uid}: members must be contiguous and match shot durations")
            cursor = end
        covered.update(unit_shots)
        hold = unit.get("tail_hold_seconds", 0)
        if not members or not _number(hold) or cursor + hold != duration:
            errors.append(f"{uid}: member durations plus explicit tail hold must equal request duration")
        source_entry = _source_section(project, unit.get("prompt_source"), errors, f"{uid}.prompt_source")
        if source_entry:
            body = _prompt_body(source_entry[0], source_entry[1])
            if not source_entry[1].startswith("MOTION-") or body != unit.get("video_prompt"):
                errors.append(f"{uid}: unit prompt must exactly match canonical MOTION source")
            if any(not re.search(r"(?<![A-Za-z0-9_-])" + re.escape(sid) + r"(?![A-Za-z0-9_-])", source_entry[2]) for sid in unit_shots):
                errors.append(f"{uid}: MOTION source must explicitly link every member SHOT")
        cost = unit.get("estimated_cost")
        if not _number(cost):
            errors.append(f"{uid}: finite nonnegative estimated_cost required")
        refs = unit.get("reference_bindings", [])
        if not isinstance(refs, list) or len(refs) > min(maximum_refs, 16):
            errors.append(f"{uid}: reference count exceeds selected model/production interface")
            continue
        # A unit may reorder references, but must retain each member's declared duties.
        for sid in unit_shots:
            for ref in shots[sid].get("reference_bindings", []):
                matching = [r for r in refs if r.get("name") == ref.get("name")]
                if len(matching) != 1 or any(matching[0].get(k) != ref.get(k) for k in ("path", "role", "controls", "must_not_control")):
                    errors.append(f"{uid}: missing or changed member reference {ref.get('name')}")
        if len({r.get("path") for r in refs}) != len(refs) or [r.get("slot") for r in refs] != list(range(1, len(refs) + 1)):
            errors.append(f"{uid}: reference paths must be unique; slots contiguous")
        for ref in refs:
            if any(not ref.get(k) for k in ("name", "label", "path", "role", "purpose", "controls", "must_not_control")) or ref.get("review_status") not in {"passed", "approved"}:
                errors.append(f"{uid}: incomplete or unreviewed reference binding")
            if ref.get("role") not in caps.get("reference_roles", []):
                errors.append(f"{uid}: reference role unsupported by model")
            path = project_path(project, ref.get("path", ""))
            if not path.is_file():
                errors.append(f"{uid}: reference file missing")
                continue
            if ref.get("sha256") and file_digest(path) != ref["sha256"]:
                errors.append(f"{uid}: reference sha256 mismatch")
            if ref.get("role") not in {"reference_audio", "reference_video"}:
                if ref.get("adapted_aspect_ratio") != source:
                    errors.append(f"{uid}: reference adapted_aspect_ratio differs from source ratio")
                info = media_info(path)
                video = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
                if not video.get("height") or abs(video.get("width", 0) / video["height"] - _ratio(source)) > 0.01:
                    errors.append(f"{uid}: actual reference pixels differ from source ratio")
        first = sum(r.get("role") == "first_frame" for r in refs)
        last = sum(r.get("role") == "last_frame" for r in refs)
        mode = plan.get("frame_mode")
        if mode == "first_to_last" and (first != 1 or last != 1 or not unit.get("transition_plan")):
            errors.append(f"{uid}: first_to_last requires target first/last files and transition_plan")
        if mode == "first_to_last" and unit.get("transition_plan"):
            from validate_video_contract import TRANSITION_KEYS
            if any(unit["transition_plan"].get(k) in (None, "", []) for k in TRANSITION_KEYS):
                errors.append(f"{uid}: incomplete transition_plan")
        if mode != "first_to_last" and last:
            errors.append(f"{uid}: last_frame input only belongs to supported first_to_last mode")
        if mode == "single_reference" and len(refs) != 1:
            errors.append(f"{uid}: single_reference requires exactly one reference")
        if plan.get("generation_mode") == "image_to_video" and not any(r.get("role") != "reference_audio" for r in refs):
            errors.append(f"{uid}: image_to_video requires real visual reference")
    if covered != set(shots):
        errors.append("generation_units: each SHOT must be mapped exactly once")


def validate_execution(project: Path, document: dict[str, Any], errors: list[str]) -> None:
    """Called only at compilation, after readiness. Does not grant confirmation."""
    if document["workflow_plan"].get("contract_version") != "1.1":
        errors.append("production requires contract 1.1; migrate legacy manifest before compiling")
        return
    current = request_hash(project, document)
    plan = document["workflow_plan"]
    expected = registry_for(project, document)["tools"][plan["route"]]["readiness"]
    receipts = document.get("provider_readiness_evidence", [])
    if not isinstance(receipts, list):
        receipts = []
    for provider in expected:
        matching = [r for r in receipts if r.get("provider") == provider]
        if len(matching) != 1:
            errors.append(f"readiness: exactly one receipt required for {provider}")
            continue
        receipt = matching[0]
        age = (datetime.now(timezone.utc) - timestamp(receipt.get("checked_at"))).total_seconds()
        if any(receipt.get(k) is not True for k in ("endpoint_reachable", "workflow_verified", "request_supported")) or receipt.get("status") != "pass" or receipt.get("request_hash") != current or not 0 <= age <= plan.get("readiness_max_age_seconds", 1800):
            errors.append(f"readiness: stale, failed or request-mismatched receipt for {provider}")
        target = plan.get("readiness_targets", {}).get(provider, plan)
        spec = target.get('request_spec', plan.get('request_spec'))
        if not isinstance(spec, dict) or not (spec.get('required_inputs') or spec.get('required_nodes')) or receipt.get('request_spec_hash') != digest(spec):
            errors.append(f'readiness: request capability spec missing or mismatched for {provider}')
        if receipt.get("model_id") != plan.get("model_id") or receipt.get("workflow_id") != target.get("workflow_id") or receipt.get("workflow_config_hash") != target.get("workflow_config_hash"):
            errors.append(f"readiness: model/workflow mismatch for {provider}")
        if receipt.get("evidence_path"):
            evidence = project_path(project, receipt["evidence_path"])
            if not evidence.is_file() or file_digest(evidence) != receipt.get("evidence_sha256"):
                errors.append(f"readiness: changed external evidence for {provider}")
    scope = document.get("production_scope", {})
    ids = scope.get("unit_ids", [])
    units = {u["unit_id"]: u for u in document["generation_units"]}
    if not isinstance(ids, list) or not ids or len(set(ids)) != len(ids) or any(i not in units for i in ids):
        errors.append("production_scope: unique existing unit_ids required")
        return
    limit, concurrency = scope.get("cost_limit"), scope.get("max_concurrency")
    if not _number(limit) or sum(units[i]["estimated_cost"] for i in ids) > limit:
        errors.append("production_scope: total estimated cost exceeds explicit cost_limit")
    ceiling = plan.get("concurrency_limit")
    if not isinstance(concurrency, int) or isinstance(concurrency, bool) or not isinstance(ceiling, int) or isinstance(ceiling, bool) or not 1 <= concurrency <= ceiling:
        errors.append("production_scope: max_concurrency exceeds positive plan concurrency_limit")
    if not isinstance(scope.get("currency"), str) or not scope["currency"].strip():
        errors.append("production_scope: currency required")
    selected_shots = {m["shot_id"] for i in ids for m in units[i]["members"]}
    if any(s["production_status"] in {"submitted", "complete"} for s in document["shot_manifest"] if s["shot_id"] in selected_shots):
        errors.append("production_scope: already submitted/complete unit; collect or create new version")
    if scope.get("phase") == "validation":
        if len(ids) != 1 or plan.get("validation_shot") not in selected_shots:
            errors.append("production_scope: validation submits exactly one unit containing validation_shot")
    elif scope.get("phase") == "batch":
        evidence = document.get("validation_evidence", {})
        validation_shot = next((s for s in document['shot_manifest'] if s['shot_id'] == plan.get('validation_shot')), {})
        if evidence.get("request_hash") != current or evidence.get("status") != "passed" or evidence.get("shot_id") != plan.get("validation_shot") or not evidence.get("qa_source") or not evidence.get('provider_job_id') or plan.get('status') != 'validation_passed' or validation_shot.get('validation_status') != 'passed':
            errors.append("validation_evidence: passed QA bound to current request and validation_shot required")
        else:
            path = project_path(project, evidence.get("result_path", ""))
            if not path.is_file() or file_digest(path) != evidence.get("result_sha256"):
                errors.append("validation_evidence: actual result missing or changed")
            else:
                info = media_info(path)
                stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
                if not stream:
                    errors.append("validation_evidence: result has no readable video stream")
                else:
                    unit = next(u for u in document['generation_units'] if any(m['shot_id'] == plan['validation_shot'] for m in u['members']))
                    actual_duration = float(info.get('format', {}).get('duration', 0))
                    if abs(actual_duration - unit['duration_seconds']) > 0.25:
                        errors.append('validation_evidence: actual duration differs from validation request')
                    if abs(stream.get('width', 0) / stream.get('height', 1) - _ratio(plan['source_aspect_ratio'])) > 0.01:
                        errors.append('validation_evidence: actual source aspect ratio differs')
                    if any(b.get('source') == 'model_generated' for b in validation_shot.get('audio_bindings', [])) and not any(s.get('codec_type') == 'audio' for s in info.get('streams', [])):
                        errors.append('validation_evidence: declared native audio missing from result')
            qa = project_path(project, evidence["qa_source"])
            if not qa.is_file() or file_digest(qa) != evidence.get("qa_sha256"):
                errors.append("validation_evidence: QA record missing or changed")
    else:
        errors.append("production_scope.phase: validation or batch required")
