#!/usr/bin/env python3
"""Read-only endpoint, workflow and request capability check.

The full BASE is never printed or persisted by this script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

from contract_checks import project_path, request_hash
from tool_registry import digest, file_digest


def get_json(base: str, path: str, timeout: float) -> tuple[int, Any]:
    url = base.rstrip("/") + path
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read(2 * 1024 * 1024)
        return response.status, json.loads(body.decode("utf-8"))


def _summary(payload: Any) -> dict[str, Any]:
    if isinstance(payload, dict):
        return {"type": "object", "keys": sorted(str(key) for key in payload)[:80], "non_empty": bool(payload)}
    if isinstance(payload, list):
        return {"type": "array", "items": len(payload), "non_empty": bool(payload)}
    return {"type": type(payload).__name__, "non_empty": payload not in (None, "", [])}


def _base_evidence(base: str) -> dict[str, str]:
    parsed = urlsplit(base)
    host = parsed.hostname or "unknown-host"
    return {
        "base_fingerprint": hashlib.sha256(base.encode("utf-8")).hexdigest()[:16],
        "instance_host": host,
        "scheme": parsed.scheme or "unknown",
    }


def _load_request_spec(path: str | None) -> dict[str, Any] | None:
    if not path:
        return None
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("request spec must be an object")
    return payload


def _capability_check(spec: dict[str, Any] | None, available: set[str]) -> tuple[bool, list[str]]:
    if spec is None:
        return False, ["request spec is required; endpoint reachability alone is insufficient"]
    required = spec.get("required_inputs") or spec.get("required_nodes", [])
    if not isinstance(required, list) or not required or not all(isinstance(item, str) and item for item in required):
        return False, ["request spec required_inputs must be a non-empty string list"]
    missing = [item for item in required if item not in available]
    return not missing, [f"required input unavailable: {item}" for item in missing]


def check_h3(base: str, timeout: float, workflow_id: str, request_spec: dict[str, Any] | None) -> dict[str, Any]:
    endpoints = ["/api/health", "/api/gpu/info", "/api/comfy/status"]
    results: dict[str, Any] = {}
    errors: list[str] = []
    reachable = True
    for endpoint in endpoints:
        try:
            status, payload = get_json(base, endpoint, timeout)
            results[endpoint] = {"http_status": status, "summary": _summary(payload)}
            if status < 200 or status >= 300 or not _summary(payload)["non_empty"]:
                reachable = False
                errors.append(f"{endpoint}: invalid HTTP status or empty JSON")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            reachable = False
            errors.append(f"{endpoint}: {exc}")
    try:
        comfy = get_json(base, "/api/comfy/status", timeout)[1]
        if not isinstance(comfy, dict) or comfy.get("running") is not True:
            errors.append("/api/comfy/status: running is not true")
    except (OSError, ValueError, json.JSONDecodeError):
        pass

    listing_payload: Any = None
    config_payload: Any = None
    try:
        status, listing_payload = get_json(base, "/api/workflow/list", timeout)
        results["/api/workflow/list"] = {"http_status": status, "summary": _summary(listing_payload)}
        if status < 200 or status >= 300:
            errors.append("/api/workflow/list: HTTP status is not successful")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        errors.append(f"/api/workflow/list: {exc}")
    workflows = listing_payload.get("workflows") if isinstance(listing_payload, dict) else listing_payload
    if not isinstance(workflows, list) or not workflows:
        errors.append("/api/workflow/list: workflows must be a non-empty list")
        workflows = []
    workflow_ids = {str(item.get("id")) for item in workflows if isinstance(item, dict) and item.get("id") is not None}
    if workflow_id not in workflow_ids:
        errors.append(f"workflow_id not found: {workflow_id}")
    try:
        safe_id = quote(workflow_id, safe="")
        status, config_payload = get_json(base, f"/api/workflow/config/{safe_id}", timeout)
        results["/api/workflow/config/{workflow_id}"] = {"http_status": status, "summary": _summary(config_payload)}
        if status < 200 or status >= 300 or not isinstance(config_payload, dict) or not config_payload:
            errors.append("/api/workflow/config/{workflow_id}: empty or invalid config")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        errors.append(f"/api/workflow/config/{{workflow_id}}: {exc}")
    available: set[str] = set()
    if isinstance(config_payload, dict):
        for key in ("apiNames", "enabledParams", "inputs"):
            value = config_payload.get(key)
            if isinstance(value, list):
                available.update(str(item) for item in value)
            elif isinstance(value, dict):
                available.update(str(item) for item in value)
    request_supported, capability_errors = _capability_check(request_spec, available)
    errors.extend(capability_errors)
    return {
        "provider": "minimax-h3",
        **_base_evidence(base),
        "workflow_id": workflow_id,
        "workflow_config_hash": digest(config_payload),
        "status": "pass" if reachable and not errors else "blocked",
        "endpoint_reachable": reachable,
        "workflow_verified": not any("workflow" in error or "config" in error for error in errors),
        "request_supported": request_supported,
        "errors": errors,
        "endpoints": results,
    }


def check_comfyui(base: str, timeout: float, workflow_id: str, request_spec: dict[str, Any] | None, workflow_json_path: str | None) -> dict[str, Any]:
    results: dict[str, Any] = {}
    errors: list[str] = []
    reachable = True
    payloads: dict[str, Any] = {}
    for endpoint in ("/system_stats", "/queue", "/object_info"):
        try:
            status, payload = get_json(base, endpoint, timeout)
            payloads[endpoint] = payload
            results[endpoint] = {"http_status": status, "summary": _summary(payload)}
            if status < 200 or status >= 300 or not _summary(payload)["non_empty"]:
                reachable = False
                errors.append(f"{endpoint}: invalid HTTP status or empty JSON")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            reachable = False
            errors.append(f"{endpoint}: {exc}")
    object_info = payloads.get("/object_info")
    available = set(object_info) if isinstance(object_info, dict) else set()
    workflow_valid = False
    workflow_classes: set[str] = set()
    if not workflow_json_path:
        errors.append("ComfyUI workflow JSON is required to verify the selected workflow")
    else:
        try:
            workflow_payload = json.loads(Path(workflow_json_path).read_text(encoding="utf-8"))
            if not isinstance(workflow_payload, dict) or not workflow_payload:
                errors.append("ComfyUI workflow JSON must be a non-empty object")
            else:
                invalid_nodes = [node_id for node_id, node in workflow_payload.items() if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict) or not isinstance(node.get("class_type"), str)]
                if invalid_nodes:
                    errors.append(f"ComfyUI workflow JSON has invalid nodes: {invalid_nodes[:5]}")
                else:
                    workflow_valid = True
                    workflow_classes = {str(node["class_type"]) for node in workflow_payload.values()}
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"ComfyUI workflow JSON: {exc}")
    errors.extend(f"workflow node unavailable: {node}" for node in workflow_classes if node not in available)
    required_nodes = (request_spec or {}).get("required_nodes", [])
    if not isinstance(required_nodes, list) or not all(isinstance(item, str) and item for item in required_nodes):
        errors.append("request spec required_nodes must be a string list")
    else:
        errors.extend(f"required node unavailable: {node}" for node in required_nodes if node not in available)
    request_supported, capability_errors = _capability_check(request_spec, available)
    errors.extend(capability_errors)
    return {
        "provider": "comfyui",
        **_base_evidence(base),
        "workflow_id": workflow_id,
        "workflow_config_hash": digest(workflow_payload) if workflow_json_path and workflow_valid else "none",
        "status": "pass" if reachable and not errors else "blocked",
        "endpoint_reachable": reachable,
        "workflow_verified": bool(workflow_id and workflow_valid and isinstance(object_info, dict) and object_info),
        "request_supported": request_supported,
        "errors": errors,
        "endpoints": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only provider readiness check without printing BASE")
    parser.add_argument("provider", choices=("h3", "comfyui", "external"))
    parser.add_argument("base", nargs="?", help="BASE copied from the current mirror panel")
    parser.add_argument("--workflow-id", required=True, help="Selected workflow identity")
    parser.add_argument("--request-spec", required=True, help="JSON request capability spec")
    parser.add_argument("--workflow-json", help="Exported ComfyUI API workflow JSON")
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--evidence", help="Project-relative external capability evidence JSON")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        request_spec = _load_request_spec(args.request_spec)
        document = json.loads(args.manifest.read_text(encoding="utf-8"))
        plan = document["workflow_plan"]
        if args.provider == "external":
            if not args.evidence:
                raise ValueError("external evidence is required")
            path = project_path(args.project, args.evidence)
            raw_evidence = json.loads(path.read_text(encoding="utf-8"))
            allowed = {"provider", "model_id", "workflow_id", "workflow_config_hash", "checked_at", "endpoint_reachable", "workflow_verified", "request_supported", "available_inputs", "summary"}
            result = {k: v for k, v in raw_evidence.items() if k in allowed}
            if any(result.get(k) is not True for k in ("endpoint_reachable", "workflow_verified", "request_supported")) or not result.get("checked_at"):
                raise ValueError("external evidence must record actual endpoint/workflow/request checks and checked_at")
            supported, failures = _capability_check(request_spec, set(result.get("available_inputs", [])))
            result.update(status="pass" if supported else "blocked", errors=failures, evidence_path=args.evidence, evidence_sha256=file_digest(path))
        else:
            if not args.base:
                raise ValueError("current BASE is required")
            result = check_h3(args.base, args.timeout, args.workflow_id, request_spec) if args.provider == "h3" else check_comfyui(args.base, args.timeout, args.workflow_id, request_spec, args.workflow_json)
            result.update(checked_at=datetime.now(timezone.utc).isoformat(), model_id=plan["model_id"])
        target = plan.get("readiness_targets", {}).get(result["provider"], plan)
        if request_spec != target.get('request_spec', plan.get('request_spec')):
            result['status'] = 'blocked'
            result.setdefault('errors', []).append('request spec differs from selected manifest requirements')
        if result.get("workflow_id") != args.workflow_id or result.get("workflow_id") != target.get("workflow_id") or result.get("workflow_config_hash") != target.get("workflow_config_hash") or result.get("model_id") != plan["model_id"]:
            result["status"] = "blocked"
            result.setdefault("errors", []).append("model/workflow/config differs from selected capability snapshot")
        result["request_hash"] = request_hash(args.project, document)
        result['request_spec_hash'] = digest(request_spec)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"status": "blocked", "errors": [str(exc)]}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
