#!/usr/bin/env python3
"""Compile verified request units to real production jobs or external handoffs."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any

from contract_checks import registry_for, request_hash, validate_execution
from tool_registry import digest
from validate_video_contract import validate


def production_module():
    path = Path(__file__).resolve().parents[2] / "short-drama-produce/scripts/production_tool.py"
    spec = importlib.util.spec_from_file_location("router_production_tool", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def binding_for_adapter(ref: dict[str, Any]) -> dict[str, Any]:
    def items(value):
        return value if isinstance(value, list) else [v.strip() for v in re.split(r"[、,，]", value) if v.strip()]
    binding = {"slot_id": ref["name"], "order": ref["slot"], "path": ref["path"], "label": ref["label"], "role": ref["role"], "may_control": items(ref["controls"]), "must_not_control": items(ref["must_not_control"])}
    if "character" in ref:
        binding["character"] = ref["character"]
    return binding


def build_bundle(manifest: dict[str, Any], adapter: str, project: Path) -> dict[str, Any]:
    project = (project or Path.cwd()).resolve()
    validation = validate(project, manifest)
    if validation["status"] != "pass":
        raise ValueError("manifest contract blocked: " + "; ".join(validation["errors"][:5]))
    errors: list[str] = []
    try:
        validate_execution(project, manifest, errors)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        errors.append(str(exc))
    if errors:
        raise ValueError("execution blocked: " + "; ".join(errors[:5]))
    plan, scope = manifest["workflow_plan"], manifest["production_scope"]
    tool = registry_for(project, manifest)["tools"][plan["route"]]
    external = plan["execution_mode"] == "external"
    if not external and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", adapter):
        raise ValueError("configured adapter profile is required")
    if not external and plan.get("adapter_profile") != adapter:
        raise ValueError("adapter profile differs from selected workflow_plan.adapter_profile")
    fingerprint = request_hash(project, manifest)
    namespace = digest({"project": manifest.get("project_id", project.name), "episode": manifest.get("episode_id")})[:12]
    producer = None if external else production_module()
    payloads, mapping = {}, []
    for unit in manifest["generation_units"]:
        if unit["unit_id"] not in scope["unit_ids"]:
            continue
        uid = unit["unit_id"]
        parameters = {**plan.get("parameters", {}), **unit.get("parameters", {})}
        keys = tool.get("parameter_map", {"duration": "duration", "aspect_ratio": "ratio", "prompt_language": "prompt_language"})
        for field, value in (("duration", unit["duration_seconds"]), ("aspect_ratio", plan["source_aspect_ratio"]), ("prompt_language", plan["prompt_language"])):
            key = keys.get(field)
            if not key:
                raise ValueError(f"tool parameter_map missing {field}")
            if key in parameters and parameters[key] != value:
                raise ValueError(f"unit {uid}: explicit parameter {key} conflicts with request contract")
            parameters[key] = value
        source, entry = unit["prompt_source"].rsplit(":", 1)
        job_id = f"JOB-{namespace}-{uid[:28]}-{digest(uid)[:8]}-{fingerprint[:10]}"
        bindings = [binding_for_adapter(r) for r in unit["reference_bindings"]]
        job = {"schema_version": "1.0", "job_id": job_id, "modality": "video", "adapter": adapter, "source": source, "source_entry": entry, "prompt": unit["video_prompt"], "reference_bindings": bindings, "references": [r["path"] for r in bindings], "outputs": [f"production/videos/{uid}-{fingerprint[:10]}.mp4"], "parameters": parameters, "overwrite": False}
        if external:
            payload = {"kind": "external_handoff", "tool": plan["route"], "model_id": plan["model_id"], "request_hash": fingerprint, "requires_current_preview_confirmation": True, "request": job}
            filename = f"handoff-{uid}.json"
        else:
            producer._normalize_job(project, job)
            payload, filename = job, f"{job_id}.json"
        payloads[filename] = payload
        mapping.append({"unit_id": uid, "file": filename, "payload_hash": digest(payload), "members": unit["members"], "tail_hold_seconds": unit.get("tail_hold_seconds", 0), "output": job["outputs"][0], "motion_id": entry, "estimated_cost": unit["estimated_cost"]})
    payloads["routing-map.json"] = {"schema_version": "1.1", "request_hash": fingerprint, "manifest_hash": digest(manifest), "production_scope": scope, "execution_mode": plan["execution_mode"], "adapter": adapter, "units": mapping}
    return payloads


def compile_jobs(manifest: dict[str, Any], output_dir: Path, adapter: str = "", project: Path | None = None, overwrite: bool = False) -> list[Path]:
    project = (project or Path.cwd()).resolve()
    payloads = build_bundle(manifest, adapter, project)
    mapping = payloads['routing-map.json']['units']
    output_dir = output_dir.resolve()
    if output_dir == project or output_dir in project.parents:
        raise ValueError("compiled bundle must not replace project or ancestor directory")
    if output_dir.exists() and (not overwrite or not (output_dir / "routing-map.json").is_file()):
        raise ValueError("output exists; overwrite only an existing compiled bundle explicitly")
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix=output_dir.name + ".", dir=output_dir.parent))
    backup = None
    try:
        for filename, payload in payloads.items():
            (temp_dir / filename).write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        if output_dir.exists():
            backup = Path(tempfile.mkdtemp(prefix=output_dir.name + ".previous.", dir=output_dir.parent))
            backup.rmdir()
            os.replace(output_dir, backup)
        try:
            os.replace(temp_dir, output_dir)
        except Exception:
            if backup:
                os.replace(backup, output_dir)
                backup = None
            raise
        if backup:
            shutil.rmtree(backup)
    finally:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
    return [output_dir / item["file"] for item in mapping]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--project", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--adapter", default="")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    try:
        document = json.loads(args.manifest.read_text(encoding="utf-8"))
        jobs = compile_jobs(document, args.out, args.adapter, args.project or args.manifest.parent, args.overwrite)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"status": "blocked", "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"status": "pass", "jobs": [str(p) for p in jobs]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
