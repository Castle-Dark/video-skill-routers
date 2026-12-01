#!/usr/bin/env python3
"""Preview and mirror explicit project records to the six local creation tools.

This transports records; it never invokes generation, approves references or QA,
deletes records, or writes creative Markdown back from a dashboard.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

DEFAULT_ENDPOINTS = {
    'project-vault': 'http://127.0.0.1:8868', 'prompt-vault': 'http://127.0.0.1:8867',
    'shot-desk': 'http://127.0.0.1:8869', 'gen-log': 'http://127.0.0.1:8872',
    'media-tools': 'http://127.0.0.1:8870', 'skill-desk': 'http://127.0.0.1:8871',
}
# Collection path for create; detail path for read/update; required parent kind.
SPECS = {
    ('project-vault','project'): ('/api/projects','/api/projects/{id}', None),
    ('project-vault','script'): ('/api/projects/{parent}/scripts','/api/scripts/{id}', 'project'),
    ('project-vault','character'): ('/api/projects/{parent}/characters','/api/characters/{id}', 'project'),
    ('project-vault','shot'): ('/api/projects/{parent}/shots','/api/shots/{id}', 'project'),
    ('project-vault','video'): ('/api/projects/{parent}/videos','/api/videos/{id}', 'project'),
    ('prompt-vault','asset'): ('/api/assets','/api/assets/{id}', None),
    ('shot-desk','project'): ('/api/projects','/api/projects/{id}', None),
    ('shot-desk','shot'): ('/api/projects/{parent}/shots','/api/shots/{id}', 'project'),
    ('gen-log','task'): ('/api/tasks','/api/tasks/{id}', None),
}
FIELDS = {
    ('project-vault','project'): 'title status genre synopsis episode_count cover_ref',
    ('project-vault','script'): 'title content',
    ('project-vault','character'): 'name role description appearance prompt_ref',
    ('project-vault','shot'): 'episode scene_num shot_num description character_ids camera duration_sec prompt status model_used gen_result_path cost notes',
    ('project-vault','video'): 'title episode path file_size duration_sec notes',
    ('prompt-vault','asset'): 'title category prompt tags notes',
    ('prompt-vault','image'): 'file',
    ('shot-desk','project'): 'title genre',
    ('shot-desk','shot'): 'episode scene_num shot_num description characters camera duration_sec prompt status sort_order',
    ('gen-log','task'): 'title prompt_positive prompt_negative model model_version ref_asset_id ref_image_path shot_id status result_path result_url error_msg cost_usd tokens_in tokens_out duration_sec tags notes',
    ('media-tools','scan'): 'directory extensions',
    ('skill-desk','scan'): 'directory',
}

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()

def save_json(path, value):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    temporary.replace(path)

def validate_endpoints(endpoints):
    if set(endpoints) != set(DEFAULT_ENDPOINTS):
        raise ValueError('endpoints 必须包含六个工具名称')
    for url in endpoints.values():
        parts=urlparse(url)
        if (parts.scheme!='http' or parts.hostname not in {'127.0.0.1','localhost','::1'}
                or not parts.port or parts.username or parts.password or parts.path not in {'','/'}
                or parts.query or parts.fragment):
            raise ValueError('工具地址仅允许带端口的本机 HTTP 根地址')

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError('本机工具不应重定向；请核对工具端口')

def request(base, path, method='GET', data=None, raw=None):
    body=raw if raw is not None else None if data is None else json.dumps(data,ensure_ascii=False,allow_nan=False).encode('utf-8')
    req=Request(base.rstrip('/')+path,data=body,method=method,
                headers={'Content-Type':'application/octet-stream' if raw is not None else 'application/json'})
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=10) as response:
        return json.load(response)

def doctor(endpoints):
    validate_endpoints(endpoints)
    checks=[]
    for app,base in endpoints.items():
        try:
            response=request(base,'/api/stats')
            checks.append({'app':app,'url':base,'status':'pass' if isinstance(response,dict) else 'blocked'})
        except (OSError,ValueError) as exc:
            checks.append({'app':app,'url':base,'status':'blocked','error':str(exc)})
    return {'status':'pass' if all(c['status']=='pass' for c in checks) else 'blocked','checks':checks}

def local_path(project, relative):
    relative=Path(relative)
    path=(project/relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(project):
        raise ValueError('文件路径必须位于项目内，不能越界')
    if not path.exists():
        raise ValueError(f'项目文件不存在: {relative}')
    return path

def resolve(value, project, ids):
    if isinstance(value,list):
        return [resolve(v,project,ids) for v in value]
    if isinstance(value,dict):
        if set(value)=={'$id'}:
            if value['$id'] not in ids or str(ids[value['$id']]).startswith('<scan:'):
                raise ValueError(f"引用必须先定义: {value['$id']}")
            return ids[value['$id']]
        if set(value)=={'$text'}:
            return local_path(project,value['$text']).read_text(encoding='utf-8-sig')
        if set(value)=={'$path'}:
            return str(local_path(project,value['$path']))
        if any(key.startswith('$') for key in value):
            raise ValueError('未知传输字段；仅支持 $id、$text、$path')
        return {k:resolve(v,project,ids) for k,v in value.items()}
    return value

def state_path(project):
    return project/'.ai-video/local-tools.json'

def read_state(project, project_key):
    project=Path(project).resolve()
    path=state_path(project)
    state=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {
        'schema_version':1,'project_key':project_key,'project_root':str(project),'records':{},'pending':None}
    if state.get('project_key')!=project_key or state.get('project_root')!=str(project):
        raise ValueError('项目编号或路径与映射不一致；移动项目后先核对映射')
    return state

def write_state(project,state):
    save_json(state_path(Path(project)),state)

def normalize(app,kind,data):
    if app=='project-vault' and kind=='shot' and isinstance(data.get('character_ids'),str):
        data={**data,'character_ids':json.loads(data['character_ids'])}
    return data

def preview(project, packet, endpoints):
    project=Path(project).resolve()
    validate_endpoints(endpoints)
    if packet.get('schema_version')!=1 or not packet.get('project_key'):
        raise ValueError('同步包需要 schema_version=1 和 project_key')
    state=read_state(project,packet['project_key'])
    if state.get('pending'):
        raise ValueError(f"上次写入结果不明确，先核对远端记录与 pending 再恢复: {state['pending']}")
    sources={}
    if not packet.get('source_files'):
        raise ValueError('同步包必须列出实际 source_files，不能以工具记录代替创作来源')
    for relative in packet['source_files']:
        sources[relative]=hashlib.sha256(local_path(project,relative).read_bytes()).hexdigest()
    ids={}
    kinds={}
    operations=[]
    for record in packet.get('records',[]):
        key,app,kind=record['key'],record['app'],record['kind']
        if key in ids or not isinstance(key,str) or not key:
            raise ValueError(f'记录 key 必须唯一且非空: {key}')
        if app not in endpoints:
            raise ValueError(f'未知工具: {app}')
        data=resolve(record['data'],project,ids)
        if not isinstance(data,dict) or 'id' in data:
            raise ValueError('data 必须是对象；已有记录使用 existing_id 绑定')
        allowed=FIELDS.get((app,kind))
        if allowed is None:
            raise ValueError(f'不支持的记录类型: {app}/{kind}')
        unsupported=set(data)-set(allowed.split())
        if unsupported:
            raise ValueError(f'{key}: 工具不支持字段 {sorted(unsupported)}；请按实际 API 映射，不能直接传生产契约字段')
        saved=state['records'].get(key)
        if saved and (saved['app']!=app or saved['kind']!=kind or saved['url']!=endpoints[app]):
            raise ValueError(f'{key}: 工具/类型/端口变化，先核对原映射')
        if kind=='image' and app=='prompt-vault':
            parent=record.get('parent')
            if kinds.get(parent)!=(app,'asset'):
                raise ValueError(f'{key}: 图片 parent 必须引用先前的素材资产')
            file=Path(data.get('file','')).resolve()
            if not file.is_relative_to(project) or not file.is_file():
                raise ValueError('图片文件必须位于项目内')
            sha=hashlib.sha256(file.read_bytes()).hexdigest()
            if saved and (saved['sha256']!=sha or saved['parent']!=parent):
                raise ValueError(f'{key}: 图片内容或所属资产改变，请用新 key 保存新版本')
            if saved:
                asset=request(endpoints[app],'/api/assets/'+ids[parent])
                if saved['id'] not in {image['id'] for image in asset['images']}:
                    raise ValueError(f'{key}: 已映射的图片被移除，先核对映射')
            operations.append({'key':key,'app':app,'kind':kind,'parent':parent,'data':data,
                               'sha256':sha,'id':saved['id'] if saved else None,'action':'skip' if saved else 'upload'})
            ids[key]=saved['id'] if saved else f'<new:{key}>'
            kinds[key]=(app,kind)
            continue
        if kind=='scan' and app in {'media-tools','skill-desk'}:
            directory=Path(data.get('directory','')).resolve()
            if not directory.is_relative_to(project) or not directory.is_dir():
                raise ValueError('扫描目录必须位于项目内')
            # Read local inventory for preview freshness; exclude our transport state.
            inventory=[]
            for path in sorted(directory.rglob('*')):
                if path.is_file() and not path.is_relative_to(project/'.ai-video'):
                    inventory.append((str(path.relative_to(directory)),path.stat().st_size,path.stat().st_mtime_ns))
            operations.append({'key':key,'app':app,'kind':kind,'action':'scan','data':data,'inventory_hash':digest(inventory)})
            ids[key]=f'<scan:{key}>'
            kinds[key]=(app,kind)
            continue
        spec=SPECS.get((app,kind))
        if not spec:
            raise ValueError(f'不支持的记录类型: {app}/{kind}')
        parent=record.get('parent')
        if spec[2] and (parent not in ids or kinds.get(parent)!=(app,spec[2])):
            raise ValueError(f'{key}: parent 必须引用先前的同工具 {spec[2]} 记录')
        if spec[2] and saved and saved.get('parent')!=parent:
            raise ValueError(f'{key}: 不能将已映射的记录移到其他项目')
        existing=record.get('existing_id')
        if existing and (not str(existing).isalnum() or saved and saved['id']!=existing):
            raise ValueError(f'{key}: existing_id 与映射不一致或格式无效')
        rid=saved['id'] if saved else existing
        current=normalize(app,kind,request(endpoints[app],spec[1].format(id=rid))) if rid else {}
        if rid and spec[2] and current.get('project_id')!=ids[parent]:
            raise ValueError(f'{key}: 已有记录的所属项目与 parent 不一致')
        if spec[2] and kind=='shot':
            data['project_id']=ids[parent]
        desired=dict(data)
        if saved:
            last=saved['last']
            # Compare the server's canonical values when the source is unchanged.
            desired={k:last.get(k) if k in last and v==saved['source'].get(k) else v for k,v in data.items()}
            changed=any(current.get(k)!=v for k,v in last.items())
            desired_matches=all(current.get(k)==v for k,v in desired.items())
            if changed and not desired_matches:
                raise ValueError(f'{key}: 工具内受管理字段发生冲突；先回到来源文档合并，未覆盖')
        action='create' if not rid else 'skip' if all(current.get(k)==v for k,v in desired.items()) else 'update'
        operations.append({'key':key,'app':app,'kind':kind,'parent':parent,'id':rid,
                           'action':action,'data':data,'before':current})
        ids[key]=rid or f'<new:{key}>'
        kinds[key]=(app,kind)
    if not operations:
        raise ValueError('同步包没有记录')
    plan={'schema_version':1,'project_key':packet['project_key'],'project_root':str(project),
          'endpoints':endpoints,'source_hashes':sources,'state_hash':digest(state),'operations':operations}
    return {**plan,'preview_hash':digest(plan)}

@contextmanager
def locked(project):
    path=project/'.ai-video/local-tools.lock'
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        lock=path.open('x')
    except FileExistsError:
        raise ValueError('另一个同步正在执行；如进程已退出，核对 pending 后移除遗留 lock')
    try:
        lock.write('local_tools_bridge apply\n')
        lock.close()
        yield
    finally:
        path.unlink()

def apply(project, packet, endpoints, approved_preview):
    project=Path(project).resolve()
    with locked(project):
        plan=preview(project,packet,endpoints)
        if plan!=approved_preview:
            raise ValueError('预览已失效：来源、数据、映射或工具记录已改变，请重新预览')
        state=read_state(project,packet['project_key'])
        ids={key:value['id'] for key,value in state['records'].items()}
        results={}
        records={r['key']:r for r in packet['records']}
        for operation in plan['operations']:
            key,app,kind=operation['key'],operation['app'],operation['kind']
            data=resolve(records[key]['data'],project,ids)
            if kind=='scan':
                results[key]=request(endpoints[app],'/api/scan','POST',data)
                continue
            if kind=='image':
                rid=operation['id']
                if operation['action']=='upload':
                    state['pending']={'key':key,'app':app,'kind':kind,'action':'upload','parent_id':ids[operation['parent']]}
                    write_state(project,state)
                    response=request(endpoints[app],'/api/assets/'+ids[operation['parent']]+'/images','POST',
                                     raw=Path(data['file']).read_bytes())
                    rid=response['id']
                ids[key]=rid
                state['records'][key]={'app':app,'kind':kind,'id':rid,'url':endpoints[app],
                                       'parent':operation['parent'],'sha256':operation['sha256']}
                state['pending']=None
                write_state(project,state)
                results[key]={'id':rid,'action':operation['action']}
                continue
            spec=SPECS[(app,kind)]
            parent=operation['parent']
            if spec[2] and kind=='shot':
                data['project_id']=ids[parent]
            rid=operation['id']
            response=operation['before']
            if operation['action']!='skip':
                # Save before each write: unknown POST outcomes must never be auto-retried.
                state['pending']={'key':key,'app':app,'kind':kind,'action':operation['action'],'id':rid,
                                  'preview_hash':plan['preview_hash']}
                write_state(project,state)
                path=spec[1].format(id=rid) if rid else spec[0].format(parent=ids.get(parent,''))
                payload={**operation['before'],**data} if rid else data
                response=request(endpoints[app],path,'PUT' if rid else 'POST',payload)
                rid=response['id']
            ids[key]=rid
            response=normalize(app,kind,response)
            state['records'][key]={'app':app,'kind':kind,'parent':parent,'id':rid,'url':endpoints[app],
                                   'source':data,'last':{k:response.get(k) for k in data}}
            state['pending']=None
            write_state(project,state)
            results[key]={'id':rid,'action':operation['action']}
        result={'status':'pass','preview_hash':plan['preview_hash'],'results':results}
        save_json(project/'.ai-video/local-tools-last-run.json',result)
        return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['doctor','preview','apply'])
    parser.add_argument('--project',type=Path)
    parser.add_argument('--packet',type=Path)
    parser.add_argument('--config',type=Path,help='JSON object with endpoints for all six tools')
    parser.add_argument('--out',type=Path,help='Preview output, preferably outside project media directories')
    parser.add_argument('--preview',type=Path,help='Exact reviewed preview JSON required for apply')
    args=parser.parse_args()
    try:
        endpoints=json.loads(args.config.read_text(encoding='utf-8-sig'))['endpoints'] if args.config else DEFAULT_ENDPOINTS
        if args.command=='doctor':
            result=doctor(endpoints)
        else:
            if not args.project or not args.packet:
                raise ValueError('--project 和 --packet 必填')
            packet=json.loads(args.packet.read_text(encoding='utf-8-sig'))
            if args.command=='preview':
                if not args.out:
                    raise ValueError('preview 需要 --out')
                result=preview(args.project,packet,endpoints)
                save_json(args.out,result)
                result={'status':'pass','preview':str(args.out),'preview_hash':result['preview_hash'],
                        'operations':[{'key':op['key'],'app':op['app'],'action':op['action']} for op in result['operations']]}
            else:
                if not args.preview:
                    raise ValueError('apply 需要 --preview，先展示预览并取得本次同步授权')
                result=apply(args.project,packet,endpoints,json.loads(args.preview.read_text(encoding='utf-8')))
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(json.dumps({'status':'blocked','error':str(exc)},ensure_ascii=False))
        return 2
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result.get('status')=='pass' else 2

if __name__=='__main__':
    raise SystemExit(main())
