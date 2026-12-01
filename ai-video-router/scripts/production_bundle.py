"""Recheck a compiled bundle, then prepare or run already-confirmed adapter jobs."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
from typing import Any

from compile_production_jobs import build_bundle, production_module
from tool_registry import digest


def check_bundle(project: Path, manifest: dict[str, Any], bundle: Path) -> tuple[dict[str, Any], list[Path]]:
    mapping = json.loads((bundle / 'routing-map.json').read_text(encoding='utf-8'))
    if mapping.get('execution_mode') != 'adapter':
        raise ValueError('external handoff requires its selected owner; cannot run as an adapter')
    expected = build_bundle(manifest, mapping.get('adapter', ''), project)
    if mapping != expected['routing-map.json']:
        raise ValueError('bundle no longer matches manifest; recompile and prepare again')
    jobs = []
    for unit in mapping['units']:
        relative = Path(unit['file'])
        if relative.name != unit['file']:
            raise ValueError('bundle job must be a direct child')
        path = bundle / relative
        payload = json.loads(path.read_text(encoding='utf-8'))
        if payload != expected.get(unit['file']) or digest(payload) != unit['payload_hash']:
            raise ValueError('compiled job changed; recompile and prepare again')
        jobs.append(path)
    return mapping, jobs


def prepare_bundle(project: Path, manifest: dict[str, Any], bundle: Path) -> list[dict[str, Any]]:
    _, jobs = check_bundle(project, manifest, bundle)
    producer = production_module()
    return [producer.prepare_job(project, path) for path in jobs]


def run_bundle(project: Path, manifest: dict[str, Any], bundle: Path, adapter_config: Path) -> list[dict[str, Any]]:
    mapping, jobs = check_bundle(project, manifest, bundle)
    producer = production_module()
    job_ids = [json.loads(path.read_text(encoding='utf-8'))['job_id'] for path in jobs]
    for job_id in job_ids:
        status = producer.job_status(project, job_id=job_id)
        if status.get('state') != 'confirmed':
            raise ValueError(f"{job_id}: current confirmation required; audit/collect prior attempts first")
    fingerprints = {}
    for path in jobs:
        payload = json.loads(path.read_text(encoding='utf-8'))
        expected = producer._normalize_job(project, payload)
        stored = producer._read_job(project, payload['job_id'])
        if stored['fingerprint'] != expected['fingerprint']:
            raise ValueError('stored job fingerprint differs from compiled bundle; prepare this bundle again')
        fingerprints[payload['job_id']] = expected['fingerprint']
    # No confirm call here: every job must already have explicit current confirmation.
    def run(path):
        job = json.loads(path.read_text(encoding='utf-8'))
        return producer.run_job(project, job_id=job['job_id'], adapter_config=adapter_config, expected_fingerprint=fingerprints[job['job_id']])
    results = []
    with ThreadPoolExecutor(max_workers=mapping['production_scope']['max_concurrency']) as executor:
        futures = [executor.submit(run, path) for path in jobs]
        try:
            for future in as_completed(futures):
                results.append(future.result())
        except Exception:
            for future in futures:
                future.cancel()
            raise
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check', 'prepare', 'run'])
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--adapter-config', type=Path)
    args = parser.parse_args()
    try:
        document = json.loads(args.manifest.read_text(encoding='utf-8'))
        if args.action == 'check':
            _, paths = check_bundle(args.project, document, args.bundle)
            result = {'jobs': [str(p) for p in paths]}
        elif args.action == 'prepare':
            result = {'previews': prepare_bundle(args.project, document, args.bundle)}
        else:
            if not args.adapter_config:
                raise ValueError('--adapter-config required for run')
            result = {'results': run_bundle(args.project, document, args.bundle, args.adapter_config)}
        print(json.dumps({'status': 'pass', **result}, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({'status': 'blocked', 'error': str(exc)}, ensure_ascii=False))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
