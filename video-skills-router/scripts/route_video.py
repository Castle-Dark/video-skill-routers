"""Shared, data-only handoff planner for the three video skills."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = json.loads((ROOT / 'assets/routing-contract.json').read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def canonical(name):
    return CONTRACT['aliases'].get(name, name)


def plan(context, owner, task, entry='video-skills-router'):
    """No execution or ID creation. Missing choices return a selection stage."""
    owner, entry = canonical(owner), canonical(entry)
    if owner not in CONTRACT['owners'] or entry not in {CONTRACT['coordinator'], *CONTRACT['owners']}:
        raise ValueError('请选择视频总入口、AI 视频或代码视频路线')
    result = deepcopy(context)
    shots, assets = result.setdefault('shots', []), result.setdefault('assets', [])
    shot_ids = [s['shot_id'] for s in shots]
    if len(set(shot_ids)) != len(shot_ids):
        raise ValueError('镜头 ID 重复')
    creative_ids = [s['creative_id'] for s in shots if s.get('creative_id')]
    if len(set(creative_ids)) != len(creative_ids):
        raise ValueError('创作条目映射重复')
    for item in [*shots, *assets]:
        if item.get('project_id', result.get('project_id')) != result.get('project_id'):
            raise ValueError('交接数据不属于同一项目')
    if any(a.get('shot_id') and a['shot_id'] not in shot_ids for a in assets):
        raise ValueError('素材引用了本次范围外的镜头')
    selection = result.setdefault('selection', {})
    required = ['code'] if owner == 'code-video-studio' else ['image'] if task.get('standalone_image') else ['video']
    if task.get('kind') in {'edit','review','analysis','video_plan','script_only'}:
        required = []
    if task.get('needs_image') and 'image' not in required:
        required.append('image')
    if owner == 'ai-video-router' and task.get('kind') in {'image_prompt','image_generation'} and 'image' not in required:
        required.append('image')
    missing = [kind for kind in required if not isinstance(selection.get(kind), dict) or not selection[kind].get('tool') or not selection[kind].get('model')]
    result.update(contract_version=CONTRACT['version'], coordinator=CONTRACT['coordinator'], owner=owner,
                  task=deepcopy(task), state='needs_tool_selection' if missing else 'ready', missing_tools=missing,
                  handoff_chain=[entry] if entry == owner else [entry, owner])
    identity = {k: result.get(k) for k in [*CONTRACT['shared_fields'], 'owner', 'task']}
    identity['selection'] = {kind:selection.get(kind) for kind in required}
    identity['assets'] = [a for a in assets if a.get('usage') != 'available']
    result['dispatch_key'] = digest(identity)
    return result


def handoff(context, owner, task):
    owner = canonical(owner)
    chain = context.get('handoff_chain', [])
    if owner == CONTRACT['coordinator'] or owner in chain:
        raise ValueError('交接形成循环；请返回结果，不重复调度')
    result = plan(context, owner, task, context['owner'])
    result['handoff_chain'] = [*chain, owner]
    result['return_to'] = context['owner']
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--context', type=Path, required=True)
    parser.add_argument('--owner', required=True)
    parser.add_argument('--entry', default='video-skills-router')
    args = parser.parse_args()
    try:
        document = json.loads(args.context.read_text(encoding='utf-8'))
        print(json.dumps(plan(document, args.owner, document.get('task', {}), args.entry), ensure_ascii=False, indent=2))
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(json.dumps({'state':'blocked','error':str(exc)}, ensure_ascii=False))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
