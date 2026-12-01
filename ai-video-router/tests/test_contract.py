"""Offline regressions and real short-drama prepare integration; no paid calls."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compile_production_jobs import compile_jobs, production_module
from contract_checks import request_hash, validate_execution
from tool_registry import digest, file_digest, load_registry
from validate_video_contract import validate
from check_provider_readiness import check_comfyui, check_h3


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.episode = self.root / '剧集/EP001'
        self.episode.mkdir(parents=True)
        (self.root / 'short-drama.json').write_text('{}', encoding='utf-8')
        now = datetime.now(timezone.utc)
        plan = dict(contract_version='1.1', generation_mode='text_to_video', route='h3', provider='minimax-h3', model_id='fixture-model', execution_mode='adapter', adapter_profile='fixture',
            image_workflow='none', video_workflow='fixture-workflow', provider_reference='none', workflow_id='wf-1', workflow_config_hash='config-hash', request_spec={'required_inputs':['prompt','duration']},
            prompt_dialect='generic', prompt_language='zh-CN', timeline_policy='standard', duration_policy={'source_of_truth':'分镜.md', 'unit':'per_request', 'model_min_seconds':1, 'model_max_seconds':15},
            aspect_ratio='1:1', source_aspect_ratio='1:1', delivery_aspect_ratio='16:9', aspect_adaptation='pad', frame_mode='text_only',
            validation_shot='SHOT-001', references_policy='none', audio_policy={'dialogue':'none','soundscape':'none','music':'none','loudness_target':'none'},
            postprocess='none', status='approved', subtitle_policy='none', subtitle_languages=[], prompt_plugins=[], concurrency_limit=2,
            tool_selection={'tool':'h3','model_id':'fixture-model','confirmed_at':(now-timedelta(minutes=2)).isoformat(),'prompt_started_at':(now-timedelta(minutes=1)).isoformat()},
            capabilities={'frame_modes':['text_only','single_reference','multi_reference','first_to_last'],'source_aspect_ratios':['1:1'],'native_audio':True,'max_references':8,'reference_roles':['reference_image','first_frame','last_frame'],'multi_shot':True})
        shot = dict(shot_id='SHOT-001',motion_id='MOTION-001',duration_seconds=5,duration_source='剧集/EP001/分镜.md:SHOT-001',prompt_source='剧集/EP001/视频提示词.md:MOTION-001',video_prompt='主角转身看向门口。',reference_bindings=[],audio_bindings=[],audio_status='none',start_state='背向门口',end_state='看向门口',validation_status='pending',production_status='unprepared')
        unit = dict(unit_id='GEN-001',members=[{'shot_id':'SHOT-001','start_seconds':0,'end_seconds':5}],duration_seconds=5,prompt_source=shot['prompt_source'],video_prompt=shot['video_prompt'],reference_bindings=[],estimated_cost=2)
        self.doc={'project_id':'FIXTURE','episode_id':'EP001','workflow_plan':plan,'shot_manifest':[shot],'generation_units':[unit], 'production_scope':{'phase':'validation','unit_ids':['GEN-001'],'max_concurrency':1,'cost_limit':5,'currency':'CNY'}}
        self.write_sources()
        self.receipt()

    def write_sources(self):
        (self.episode/'分镜.md').write_text('\n'.join(f"## {s['shot_id']}\n- 时长：{s['duration_seconds']} 秒\n" for s in self.doc['shot_manifest']),encoding='utf-8')
        entries={}
        for s in self.doc['shot_manifest']:
            entries[s['motion_id']]=(s['video_prompt'],[s['shot_id']],s['reference_bindings'])
        for u in self.doc['generation_units']:
            entries[u['prompt_source'].rsplit(':',1)[1]]=(u['video_prompt'],[m['shot_id'] for m in u['members']],u['reference_bindings'])
        lines=[]
        for motion,(prompt,members,refs) in entries.items():
            declaration='；'.join(f"{r['name']}（顺序：{r['slot']}）· {r['path']}《{r['label']}》（用途：{r['purpose']}；控制：{r['controls']}；不得控制：{r['must_not_control']}）" for r in refs) or '无'
            lines += [f'## {motion} · 测试镜头',f"- 分镜：{'、'.join(members)}",f'- 输入参考图：{declaration}','### 可复制提示词',*['> '+line for line in prompt.splitlines()],'']
        (self.episode/'视频提示词.md').write_text('\n'.join(lines),encoding='utf-8')

    def receipt(self, provider=None):
        plan=self.doc['workflow_plan']
        self.doc['provider_readiness_evidence']=[dict(provider=provider or plan['provider'],status='pass',checked_at=datetime.now(timezone.utc).isoformat(),request_hash=request_hash(self.root,self.doc),request_spec_hash=digest(plan['request_spec']),endpoint_reachable=True,workflow_verified=True,request_supported=True,model_id=plan['model_id'],workflow_id=plan['workflow_id'],workflow_config_hash=plan['workflow_config_hash'])]

    def compile(self, name='bundle'):
        return compile_jobs(self.doc,self.root/name,'fixture',self.root)

    def assertBlocked(self, fragment):
        result=validate(self.root,self.doc)
        self.assertEqual(result['status'],'blocked',result)
        self.assertIn(fragment,';'.join(result['errors']))

    def add_image_refs(self, last=False):
        import base64
        # Valid 1x1 RGB PNG; only ffprobe reads it, no generated reference claims.
        png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aXioAAAAASUVORK5CYII=')
        refs=[]
        for i in range(2 if last else 1):
            path=f'输入/ref-{i}.png'
            (self.root/'输入').mkdir(exist_ok=True)
            (self.root/path).write_bytes(png)
            refs.append(dict(slot=i+1,name=f'REF-{i+1}',label='主角',path=path,role=('last_frame' if i else 'first_frame') if last else 'reference_image',purpose='身份',controls='身份',must_not_control='动作',review_status='passed',adapted_aspect_ratio='1:1',source_aspect_ratio='1:1',frame_origin='target_image'))
        self.doc['workflow_plan'].update(generation_mode='image_to_video',frame_mode='first_to_last' if last else 'single_reference')
        self.doc['shot_manifest'][0]['reference_bindings']=deepcopy(refs)
        self.doc['generation_units'][0]['reference_bindings']=deepcopy(refs)
        if last:
            transition=dict(mode='first_to_last',bridge_action='转头',intermediate_beats=['准备','转头','停止'],camera_continuity='固定',environment_continuity='光线不变',last_frame_lock='看向门口',end_hold_seconds=0.5,end_hold_source='剧集/EP001/分镜.md:SHOT-001')
            self.doc['shot_manifest'][0]['transition_plan']=transition
            self.doc['generation_units'][0]['transition_plan']=transition
        self.write_sources()
        self.receipt()

    def add_second_shot(self, merged=False):
        shot=deepcopy(self.doc['shot_manifest'][0])
        shot.update(shot_id='SHOT-002',motion_id='MOTION-002',duration_source='剧集/EP001/分镜.md:SHOT-002',prompt_source='剧集/EP001/视频提示词.md:MOTION-002',video_prompt='门缓缓打开。')
        self.doc['shot_manifest'].append(shot)
        if merged:
            unit=self.doc['generation_units'][0]
            unit.update(duration_seconds=10,prompt_source='剧集/EP001/视频提示词.md:MOTION-UNIT',video_prompt='[0-5s] 主角转头。[5-10s] 门缓缓打开。')
            unit['members'].append({'shot_id':'SHOT-002','start_seconds':5,'end_seconds':10})
        else:
            unit=deepcopy(self.doc['generation_units'][0])
            unit.update(unit_id='GEN-002',prompt_source=shot['prompt_source'],video_prompt=shot['video_prompt'],members=[{'shot_id':'SHOT-002','start_seconds':0,'end_seconds':5}])
            self.doc['generation_units'].append(unit)
        self.write_sources()
        self.receipt()

    def test_real_prepare_accepts_compiled_job(self):
        jobs=self.compile()
        job=json.loads(jobs[0].read_text(encoding='utf-8'))
        self.assertEqual(job['source_entry'],'MOTION-001')
        self.assertEqual(job['parameters']['duration'],5)
        preview=production_module().prepare_job(self.root,jobs[0])
        self.assertIsInstance(preview,dict)

    def test_real_prepare_accepts_semantic_reference_labels(self):
        self.add_image_refs()
        production_module().prepare_job(self.root,self.compile()[0])

    def test_native_audio_source_independent_of_status(self):
        self.doc['workflow_plan']['audio_policy']['dialogue']='model_generated'
        self.doc['shot_manifest'][0].update(audio_status='pending',audio_bindings=[{'track':'dialogue','source':'model_generated','timecode':'0-5s','sync_status':'pending'}])
        self.assertEqual(validate(self.root,self.doc)['status'],'pass')

    def test_external_audio(self):
        self.doc['workflow_plan']['audio_policy']['dialogue']='tts'
        self.doc['shot_manifest'][0].update(audio_status='pending',audio_bindings=[{'track':'dialogue','source':'tts','timecode':'0-5s','sync_status':'pending','job_id':'TTS-1'}])
        self.assertEqual(validate(self.root,self.doc)['status'],'pass')

    def test_duplicate_audio_track_blocked(self):
        self.doc['workflow_plan']['audio_policy']['dialogue']='model_generated'
        binding={'track':'dialogue','source':'model_generated','timecode':'0-5s','sync_status':'pending'}
        self.doc['shot_manifest'][0].update(audio_status='pending',audio_bindings=[binding,binding])
        self.assertBlocked('exactly one')

    def test_native_audio_capability_blocked(self):
        self.doc['workflow_plan']['audio_policy']['dialogue']='model_generated'
        self.doc['workflow_plan']['capabilities']['native_audio']=False
        self.doc['shot_manifest'][0].update(audio_status='pending',audio_bindings=[{'track':'dialogue','source':'model_generated','timecode':'0-5s','sync_status':'pending'}])
        self.assertBlocked('native audio unsupported')

    def test_tool_must_precede_prompts(self):
        self.doc['workflow_plan']['tool_selection']['confirmed_at']=(datetime.now(timezone.utc)+timedelta(minutes=1)).isoformat()
        self.assertBlocked('before creating prompts')

    def test_missing_model_blocked(self):
        self.doc['workflow_plan']['model_id']=''
        self.assertBlocked('explicit model')

    def test_different_ratio_requires_adaptation(self):
        self.doc['workflow_plan']['aspect_adaptation']='none'
        self.assertBlocked('aspect_adaptation')

    def test_target_tail_image_can_be_generated_before_video(self):
        self.add_image_refs(last=True)
        production_module().prepare_job(self.root,self.compile()[0])

    def test_wrong_reference_ratio_blocked(self):
        self.add_image_refs()
        self.doc['generation_units'][0]['reference_bindings'][0]['adapted_aspect_ratio']='9:16'
        self.assertBlocked('adapted_aspect_ratio')

    def test_single_reference_rejects_tail(self):
        self.add_image_refs(last=True)
        self.doc['workflow_plan']['frame_mode']='single_reference'
        self.assertBlocked('last_frame input')

    def test_source_mismatch_blocked(self):
        self.doc['generation_units'][0]['video_prompt']='changed'
        self.assertBlocked('unit prompt')

    def test_invalid_member_timeline_blocked(self):
        self.doc['generation_units'][0]['members'][0]['start_seconds']=1
        self.assertBlocked('contiguous')

    def test_merged_shots_compile_one_real_job_and_mapping(self):
        self.add_second_shot(merged=True)
        jobs=self.compile()
        self.assertEqual(len(jobs),1)
        job=json.loads(jobs[0].read_text(encoding='utf-8'))
        self.assertEqual(job['parameters']['duration'],10)
        self.assertEqual(job['source_entry'],'MOTION-UNIT')
        production_module().prepare_job(self.root,jobs[0])
        mapping=json.loads((jobs[0].parent/'routing-map.json').read_text(encoding='utf-8'))
        self.assertEqual(mapping['units'][0]['members'][1]['start_seconds'],5)

    def test_model_minimum_applies_to_request_not_member(self):
        self.add_second_shot(merged=True)
        self.doc['workflow_plan']['duration_policy']['model_min_seconds']=8
        self.assertEqual(validate(self.root,self.doc)['status'],'pass')

    def test_multishot_capability_blocked(self):
        self.add_second_shot(merged=True)
        self.doc['workflow_plan']['capabilities']['multi_shot']=False
        self.assertBlocked('multi-shot')

    def test_missing_readiness_blocks_compilation_without_outputs(self):
        self.doc['provider_readiness_evidence']=[]
        with self.assertRaisesRegex(ValueError,'receipt'):
            self.compile()
        self.assertFalse((self.root/'bundle').exists())

    def test_changed_input_invalidates_readiness(self):
        self.doc['workflow_plan']['prompt_language']='en'
        with self.assertRaisesRegex(ValueError,'request-mismatched'):
            self.compile()

    def test_expired_readiness_blocked(self):
        self.doc['provider_readiness_evidence'][0]['checked_at']=(datetime.now(timezone.utc)-timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(ValueError,'stale'):
            self.compile()

    def test_budget_blocked(self):
        self.doc['production_scope']['cost_limit']=1
        with self.assertRaisesRegex(ValueError,'cost'):
            self.compile()

    def test_concurrency_blocked(self):
        self.doc['production_scope']['max_concurrency']=3
        with self.assertRaisesRegex(ValueError,'concurrency'):
            self.compile()

    def test_pending_batch_requires_actual_validation(self):
        self.doc['production_scope']['phase']='batch'
        with self.assertRaisesRegex(ValueError,'passed QA'):
            self.compile()

    def test_only_selected_unit_compiled(self):
        self.add_second_shot()
        self.assertEqual(len(self.compile()),1)

    def test_muse_external_handoff_is_not_fake_job(self):
        p=self.doc['workflow_plan']
        p.update(route='muse',provider='muse',execution_mode='external')
        p['tool_selection']['tool']='muse'
        self.receipt()
        jobs=self.compile()
        self.assertEqual(json.loads(jobs[0].read_text(encoding='utf-8'))['kind'],'external_handoff')

    def test_registry_extension_supports_image_video_and_plugin(self):
        (self.root/'plugin.md').write_text('写提示词；不提交任务。',encoding='utf-8')
        extra={'schema_version':'1.0','tools':{'gateway':{'provider':'custom','modalities':['image','video'],'readiness':['custom'],'executors':['adapter']}},'models':{'future-video':{'tool':'gateway','modality':'video','model_id':'v-next'},'future-image':{'tool':'gateway','modality':'image','model_id':'i-next'}},'prompt_plugins':{'custom-prompts':{'stage':'both','tools':['gateway'],'instruction_file':'plugin.md'}}}
        path=self.root/'registry.json'
        path.write_text(json.dumps(extra),encoding='utf-8')
        registry=load_registry(path)
        self.assertIn('future-image',registry['models'])
        p=self.doc['workflow_plan']
        p.update(route='gateway',provider='custom',model_id='v-next',model_key='future-video',prompt_plugins=['custom-prompts'])
        p['tool_selection'].update(tool='gateway',model_id='v-next')
        self.doc['tool_registry']='registry.json'
        self.receipt()
        production_module().prepare_job(self.root,self.compile()[0])
        old=request_hash(self.root,self.doc)
        (self.root/'plugin.md').write_text('修改后的插件规则',encoding='utf-8')
        self.assertNotEqual(old,request_hash(self.root,self.doc))

    def test_unknown_route_blocked(self):
        self.doc['workflow_plan']['route']='unknown'
        self.assertBlocked('unregistered')

    def test_incompatible_plugin_blocked(self):
        self.doc['workflow_plan']['prompt_plugins']=['muse-prompts']
        self.assertBlocked('incompatible')

    def test_subtitle_languages_are_not_forced_bilingual(self):
        self.doc['workflow_plan'].update(subtitle_policy='post_edit',subtitle_languages=['zh-CN'])
        self.assertEqual(validate(self.root,self.doc)['status'],'pass')

    def test_internal_grid_not_forced_into_muse_copyable_prompt(self):
        self.doc['shot_manifest'][0]['per_second_state_grid']=[{'start':i,'end':i+1,'state':'缓慢转头或保持'} for i in range(5)]
        self.assertEqual(validate(self.root,self.doc)['status'],'pass')

    def test_grid_gap_blocked(self):
        self.doc['shot_manifest'][0]['per_second_state_grid']=[{'start':0,'end':1,'state':'转头'}]
        self.assertBlocked('continuously cover')

    def test_output_cannot_replace_project(self):
        with self.assertRaisesRegex(ValueError,'project or ancestor'):
            compile_jobs(self.doc,self.root,'fixture',self.root,True)

    def test_comfy_workflow_cannot_invent_installed_node(self):
        workflow=self.root/'workflow.json'
        workflow.write_text(json.dumps({'1':{'class_type':'MissingNode','inputs':{}}}),encoding='utf-8')
        with patch('check_provider_readiness.get_json',return_value=(200,{'KSampler':{}})):
            result=check_comfyui('http://fixture',1,'wf',{'required_nodes':['MissingNode']},str(workflow))
        self.assertEqual(result['status'],'blocked')

    def test_empty_request_spec_blocked(self):
        workflow=self.root/'workflow.json'
        workflow.write_text(json.dumps({'1':{'class_type':'KSampler','inputs':{}}}),encoding='utf-8')
        with patch('check_provider_readiness.get_json',return_value=(200,{'KSampler':{}})):
            result=check_comfyui('http://fixture',1,'wf',{'required_nodes':[]},str(workflow))
        self.assertEqual(result['status'],'blocked')

    def test_batch_accepts_actual_video_and_bound_qa(self):
        self.add_second_shot()
        p=self.root/'production/sample.mp4'
        p.parent.mkdir()
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=16x16:r=5:d=5','-c:v','libx264','-pix_fmt','yuv420p',str(p)],check=True,capture_output=True)
        qa=self.root/'sample-qa.md'
        qa.write_text('PASS: synthetic fixture, no paid provider. Identity, action and sound checked for fixture.',encoding='utf-8')
        self.doc['workflow_plan']['status']='validation_passed'
        self.doc['shot_manifest'][0].update(validation_status='passed',production_status='complete')
        self.doc['production_scope'].update(phase='batch',unit_ids=['GEN-002'])
        self.doc['validation_evidence']=dict(status='passed',shot_id='SHOT-001',provider_job_id='fixture-task-001',request_hash=request_hash(self.root,self.doc),result_path='production/sample.mp4',result_sha256=file_digest(p),qa_source='sample-qa.md',qa_sha256=file_digest(qa))
        self.assertEqual(len(self.compile()),1)
        qa.write_text('changed QA',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'QA record'):
            self.compile('changed')

    def test_bundle_prepares_but_never_auto_confirms(self):
        from production_bundle import prepare_bundle, run_bundle
        self.compile()
        previews=prepare_bundle(self.root,self.doc,self.root/'bundle')
        self.assertEqual(len(previews),1)
        with self.assertRaisesRegex(ValueError,'confirmation required'):
            run_bundle(self.root,self.doc,self.root/'bundle',self.root/'absent-adapters.json')

    def test_bundle_rejects_changed_payload(self):
        from production_bundle import check_bundle
        job=self.compile()[0]
        data=json.loads(job.read_text(encoding='utf-8'))
        data['parameters']['duration']=10
        job.write_text(json.dumps(data),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'job changed'):
            check_bundle(self.root,self.doc,job.parent)

    def test_offline_run_confirmation_media_and_repeat_protection(self):
        from production_bundle import prepare_bundle, run_bundle
        from contract_checks import media_info
        self.compile()
        preview=prepare_bundle(self.root,self.doc,self.root/'bundle')[0]
        with tempfile.TemporaryDirectory() as directory:
            config=Path(directory)/'adapters.json'
            fixture=Path(__file__).with_name('media_fixture_adapter.py')
            config.write_text(json.dumps({'adapters':{'fixture':{'command':[sys.executable,str(fixture)],'timeout_seconds':30}}}),encoding='utf-8')
            production_module().confirm_job(self.root,job_id=preview['job_id'],confirmation=preview['confirmation'])
            results=run_bundle(self.root,self.doc,self.root/'bundle',config)
            self.assertEqual(len(results),1)
            output=self.root/preview['outputs'][0]
            self.assertAlmostEqual(float(media_info(output)['format']['duration']),5,places=1)
            with self.assertRaisesRegex(ValueError,'confirmation required'):
                run_bundle(self.root,self.doc,self.root/'bundle',config)

    def test_image_model_routes_to_real_image_prepare(self):
        registry=load_registry()
        self.assertIn('image',registry['tools']['comfyui']['modalities'])
        source=self.episode/'图片提示词.md'
        source.write_text('## IMG-001 · 身份图\n- 参考：无\n### 可复制提示词\n> 一位主角的身份参考图。\n',encoding='utf-8')
        job={'schema_version':'1.0','job_id':'IMAGE-FIXTURE','modality':'image','adapter':'fixture','source':'剧集/EP001/图片提示词.md','source_entry':'IMG-001','prompt':'一位主角的身份参考图。','reference_bindings':[],'outputs':['production/images/hero.png'],'parameters':{'prompt_language':'zh-CN'}}
        path=self.root/'image-job.json'
        path.write_text(json.dumps(job,ensure_ascii=False),encoding='utf-8')
        preview=production_module().prepare_job(self.root,path)
        self.assertEqual(preview['state'],'needs_confirmation')

    def test_confirmed_stored_job_cannot_replace_compiled_payload(self):
        from production_bundle import prepare_bundle, run_bundle
        jobs=self.compile()
        prepare_bundle(self.root,self.doc,self.root/'bundle')
        replacement=json.loads(jobs[0].read_text(encoding='utf-8'))
        replacement['parameters']['duration']=12
        path=self.root/'replacement-job.json'
        path.write_text(json.dumps(replacement,ensure_ascii=False),encoding='utf-8')
        producer=production_module()
        preview=producer.prepare_job(self.root,path)
        producer.confirm_job(self.root,job_id=preview['job_id'],confirmation=preview['confirmation'])
        with self.assertRaisesRegex(ValueError,'fingerprint differs'):
            run_bundle(self.root,self.doc,self.root/'bundle',self.root/'absent-config.json')

    def test_legacy_audio_read_only_compatibility(self):
        p=self.doc['workflow_plan']
        p['contract_version']='1.0'
        p['audio_policy']['dialogue']='model_generated'
        self.doc['shot_manifest'][0].update(audio_status='model_generated',audio_bindings=[{'source':'model_generated','timecode':'0-5s','sync_status':'pending'}])
        self.assertEqual(validate(self.root,self.doc)['status'],'pass')
        with self.assertRaisesRegex(ValueError,'requires contract 1.1'):
            self.compile()

    def test_actual_reference_pixels_are_checked(self):
        self.add_image_refs()
        self.doc['workflow_plan'].update(aspect_ratio='9:16',source_aspect_ratio='9:16')
        self.doc['workflow_plan']['capabilities']['source_aspect_ratios']=['9:16']
        self.doc['generation_units'][0]['reference_bindings'][0]['adapted_aspect_ratio']='9:16'
        self.assertBlocked('actual reference pixels')

    def test_h3_positive_capability_receipt(self):
        config={'inputs':['prompt','duration']}
        def response(base,path,timeout):
            if path=='/api/workflow/list':
                return 200,{'workflows':[{'id':'wf-1'}]}
            if path=='/api/workflow/config/wf-1':
                return 200,config
            return 200,{'running':True}
        with patch('check_provider_readiness.get_json',side_effect=response):
            result=check_h3('http://offline-fixture',1,'wf-1',{'required_inputs':['prompt','duration']})
        self.assertEqual(result['status'],'pass',result)
        self.assertEqual(result['workflow_config_hash'],digest(config))

    def test_comfy_positive_capability_receipt(self):
        workflow=self.root/'workflow.json'
        workflow.write_text(json.dumps({'1':{'class_type':'KSampler','inputs':{}}}),encoding='utf-8')
        with patch('check_provider_readiness.get_json',return_value=(200,{'KSampler':{}})):
            result=check_comfyui('http://offline-fixture',1,'wf-1',{'required_nodes':['KSampler']},str(workflow))
        self.assertEqual(result['status'],'pass',result)

    def test_bundle_observes_runtime_concurrency_limit(self):
        from production_bundle import prepare_bundle, run_bundle
        import threading
        import time
        self.add_second_shot()
        shot=deepcopy(self.doc['shot_manifest'][1])
        shot.update(shot_id='SHOT-003',motion_id='MOTION-003',duration_source='剧集/EP001/分镜.md:SHOT-003',prompt_source='剧集/EP001/视频提示词.md:MOTION-003',video_prompt='人物走进门。')
        self.doc['shot_manifest'].append(shot)
        unit=deepcopy(self.doc['generation_units'][1])
        unit.update(unit_id='GEN-003',prompt_source=shot['prompt_source'],video_prompt=shot['video_prompt'],members=[{'shot_id':'SHOT-003','start_seconds':0,'end_seconds':5}])
        self.doc['generation_units'].append(unit)
        self.write_sources()
        self.receipt()
        video=self.root/'sample.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=16x16:r=5:d=5','-c:v','libx264','-pix_fmt','yuv420p',str(video)],check=True,capture_output=True)
        qa=self.root/'qa.md'
        qa.write_text('PASS: offline concurrency fixture.',encoding='utf-8')
        self.doc['workflow_plan']['status']='validation_passed'
        self.doc['shot_manifest'][0].update(validation_status='passed',production_status='complete')
        self.doc['validation_evidence']=dict(status='passed',shot_id='SHOT-001',provider_job_id='offline-fixture',request_hash=request_hash(self.root,self.doc),result_path='sample.mp4',result_sha256=file_digest(video),qa_source='qa.md',qa_sha256=file_digest(qa))
        self.doc['production_scope'].update(phase='batch',unit_ids=['GEN-002','GEN-003'])
        producer=production_module()
        for limit in (1,2):
            with self.subTest(limit=limit):
                self.doc['production_scope']['max_concurrency']=limit
                name=f'bundle-{limit}'
                self.compile(name)
                previews=prepare_bundle(self.root,self.doc,self.root/name)
                for preview in previews:
                    producer.confirm_job(self.root,job_id=preview['job_id'],confirmation=preview['confirmation'])
                active=peak=calls=0
                lock=threading.Lock()
                def fake_run(*args,**kwargs):
                    nonlocal active,peak,calls
                    with lock:
                        active+=1
                        calls+=1
                        peak=max(peak,active)
                    time.sleep(0.08)
                    with lock:
                        active-=1
                    return {'status':'succeeded','fixture':True}
                with patch.object(producer,'run_job',side_effect=fake_run), patch('production_bundle.production_module',return_value=producer):
                    run_bundle(self.root,self.doc,self.root/name,self.root/'unused.json')
                self.assertEqual(calls,2)
                self.assertEqual(peak,limit)

    def test_rehashing_modified_bundle_cannot_change_manifest_parameters(self):
        from production_bundle import check_bundle
        job=self.compile()[0]
        data=json.loads(job.read_text(encoding='utf-8'))
        data['parameters']['duration']=12
        job.write_text(json.dumps(data),encoding='utf-8')
        path=job.parent/'routing-map.json'
        mapping=json.loads(path.read_text(encoding='utf-8'))
        mapping['units'][0]['payload_hash']=digest(data)
        path.write_text(json.dumps(mapping),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'no longer matches manifest|job changed'):
            check_bundle(self.root,self.doc,job.parent)

    def test_atomic_runtime_fingerprint_guard(self):
        preview=production_module().prepare_job(self.root,self.compile()[0])
        producer=production_module()
        producer.confirm_job(self.root,job_id=preview['job_id'],confirmation=preview['confirmation'])
        with self.assertRaisesRegex(ValueError,'fingerprint differs'):
            producer.run_job(self.root,job_id=preview['job_id'],adapter_config=self.root/'absent.json',expected_fingerprint='changed-request')


if __name__ == '__main__':
    unittest.main()
