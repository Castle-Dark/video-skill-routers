"""Data-only model/tool/prompt-plugin registry. Never executes plugin code."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_registry(extension: Path | None = None) -> dict[str, Any]:
    result = json.loads((ROOT / "assets/tool-registry.json").read_text(encoding="utf-8"))
    sources = [(result, ROOT)]
    if extension:
        extra = json.loads(extension.read_text(encoding="utf-8"))
        sources.append((extra, extension.resolve().parent))
    merged: dict[str, Any] = {"schema_version": "1.0", "tools": {}, "models": {}, "prompt_plugins": {}}
    for data, base in sources:
        if not isinstance(data, dict) or data.get("schema_version") != "1.0":
            raise ValueError("registry schema_version must be 1.0")
        for section in ("tools", "models", "prompt_plugins"):
            entries = data.get(section, {})
            if not isinstance(entries, dict):
                raise ValueError(f"registry {section} must be an object")
            for key, raw in entries.items():
                if not key or not isinstance(raw, dict) or key in merged[section]:
                    raise ValueError(f"registry duplicate or invalid {section} entry: {key}")
                entry = dict(raw)
                if section == "tools":
                    if not isinstance(entry.get("provider"), str) or not entry["provider"].strip():
                        raise ValueError(f"tool {key}: provider is required")
                    for field, allowed in (("modalities", {"image", "video"}), ("executors", {"adapter", "external"})):
                        values = entry.get(field)
                        if not isinstance(values, list) or not values or any(v not in allowed for v in values):
                            raise ValueError(f"tool {key}: invalid {field}")
                    ready = entry.get("readiness")
                    if not isinstance(ready, list) or not ready or any(not isinstance(v, str) or not v.strip() for v in ready):
                        raise ValueError(f"tool {key}: readiness must identify checked providers")
                elif section == "prompt_plugins":
                    if entry.get("stage") not in {"image", "video", "both"} or not isinstance(entry.get("tools"), list) or not entry["tools"]:
                        raise ValueError(f"plugin {key}: invalid stage/tools")
                    path = (base / entry.get("instruction_file", "")).resolve()
                    if not path.is_file():
                        raise ValueError(f"plugin {key}: instruction_file not found")
                    entry["instruction_file"] = str(path)
                    entry["instruction_sha256"] = file_digest(path)
                merged[section][key] = entry
    for key, model in merged["models"].items():
        tool = merged["tools"].get(model.get("tool"))
        if not tool or model.get("modality") not in tool["modalities"] or not isinstance(model.get("model_id"), str) or not model["model_id"].strip():
            raise ValueError(f"model {key}: registered tool, modality and model_id are required")
    for key, plugin in merged["prompt_plugins"].items():
        if any(t != "*" and t not in merged["tools"] for t in plugin["tools"]):
            raise ValueError(f"plugin {key}: unknown tool")
    return merged


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, help="Optional additive registry; duplicate IDs are rejected")
    args = parser.parse_args()
    try:
        registry = load_registry(args.registry)
        print(json.dumps({"status": "pass", "registry_hash": digest(registry), **registry}, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({"status": "blocked", "error": str(exc)}, ensure_ascii=False))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
