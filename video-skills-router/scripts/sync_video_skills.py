"""One-way deployment of canonical video skill packages; never deletes files."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROUTES = ('video-skills-router', 'ai-video-router', 'code-video-studio')
SKIP = {'__pycache__', '.git', '.venv', 'node_modules', '.pytest_cache'}


def sync(source, target, apply=False):
    source, target = source.resolve(), target.resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError('源与目标技能目录必须独立')
    contract = json.loads((source/'video-skills-router/assets/routing-contract.json').read_text(encoding='utf-8'))
    names = [*ROUTES, *contract['runtime_dependencies']]
    entries, changed = {}, []
    for name in names:
        folder = source/name
        if not (folder/'SKILL.md').is_file():
            raise ValueError(f'技能依赖缺失：{name}')
        for file in sorted(folder.rglob('*')):
            if not file.is_file() or file.is_symlink() or SKIP.intersection(file.parts) or file.suffix == '.pyc':
                continue
            relative = file.relative_to(source)
            destination = target/relative
            content = file.read_bytes()
            entries[relative.as_posix()] = hashlib.sha256(content).hexdigest()
            if not destination.is_file() or destination.read_bytes() != content:
                changed.append(relative.as_posix())
    # Muse's offline search resolves tools/ relative to the skill container's parent.
    library = source.parent/'tools/muse-video-prompts'
    dataset = library/'data/prompts.json'
    resources = {}
    if dataset.is_file():
        cases = json.loads(dataset.read_text(encoding='utf-8-sig'))
        paths = {'data/prompts.json','LICENSE',*[case['page'] for case in cases]}
        for name in paths:
            file = (library/name).resolve()
            if not file.is_relative_to(library.resolve()) or not file.is_file():
                raise ValueError('Muse 案例文件缺失或越界')
            relative = '../tools/muse-video-prompts/'+name
            resources[relative] = file
            entries[relative] = hashlib.sha256(file.read_bytes()).hexdigest()
            destination = target/relative
            if not destination.is_file() or destination.read_bytes() != file.read_bytes():
                changed.append(relative)
    if apply:
        for relative in changed:
            destination = target/relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(resources.get(relative,source/relative), destination)
        (target/'video-skills-sync.json').write_text(json.dumps({'version':contract['version'],'files':entries}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return {'version':contract['version'],'status':'synced' if apply or not changed else 'drift','changed':changed,'files':len(entries)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--target', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    result = sync(args.source, args.target, args.apply)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'synced' else 1


if __name__ == '__main__':
    raise SystemExit(main())
