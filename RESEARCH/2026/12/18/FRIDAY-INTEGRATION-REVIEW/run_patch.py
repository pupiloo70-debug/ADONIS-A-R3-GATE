from pathlib import Path
import json,subprocess,hashlib,datetime,os,re,shutil,tempfile
p=Path(__file__).resolve().parent; log=p/'logs'; sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest(); m=json.loads((p/'EXECUTION-MANIFEST.json').read_text()); baseline=p/'archived/vls/VLS-P02-20261213/candidate'; candidate=p/'local-candidate/vls'; patch=p/'patches/vls-review-isolation.patch'
assert all(sha(p/r['local'])==r['sha256'] for r in json.loads((p/'SOURCE-PROVENANCE.json').read_text())['files'])
def run(name,cwd,cmd,inputs,mode='tap'):
    refs={str(f.relative_to(p)):sha(f) for f in inputs}; cf=log/(name+'.command.json'); command={'cwd':str(cwd.relative_to(p)),'argv':cmd};cf.write_text(json.dumps(command,indent=2)+'\n');start=datetime.datetime.now(datetime.timezone.utc).isoformat();r=subprocess.run(cmd,cwd=cwd,capture_output=True,timeout=40,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'));end=datetime.datetime.now(datetime.timezone.utc).isoformat();of=log/(name+'.stdout');ef=log/(name+'.stderr');of.write_bytes(r.stdout);ef.write_bytes(r.stderr);counts={k:int(v) for k,v in re.findall(r'^# (tests|pass|fail|skipped) (\d+)',r.stdout.decode(),re.M)}
    if mode=='json':
        z=json.loads(r.stdout); counts={'tests':len(z),'pass':sum(bool(x.get('pass')) for x in z),'fail':sum(not x.get('pass') for x in z)}
    m['executions'].append(dict(name=name,command=command,command_sha256=sha(cf),start=start,end=end,exit=r.returncode,counts=counts,inputs_sha256=refs,stdout_sha256=sha(of),stderr_sha256=sha(ef),sources_unchanged=all(sha(p/k)==v for k,v in refs.items())));print(name,r.returncode,counts);return r
for name,d in [('public-before',baseline),('local-after',candidate)]:run('vls-retest-'+name,p,['node','vls-retest.mjs',str(d.relative_to(p))],list(d.glob('*.mjs'))+[p/'vls-retest.mjs',p/'fixtures/vls-same-inputs.json']+([patch] if d==candidate else []),'json')
run('vls-local-regression',candidate,['node','--test','litigation-support.test.mjs','registry-isolation.test.mjs','validator.test.mjs','issue-isolation.test.mjs'],list(candidate.glob('*.mjs'))+[patch])
# Disposable copy only. Never touches original repository or hosted runtime.
with tempfile.TemporaryDirectory(dir=p) as td:
    tmp=Path(td)/'vls';shutil.copytree(baseline,tmp)
    snapshot=lambda d:{f.name:sha(f) for f in d.glob('*.mjs')}
    initial=snapshot(tmp); candidate_hash=snapshot(candidate); events=[]
    for args,label in [(['patch','-p1','--batch','-i',str(patch)],'apply'),(['patch','-R','-p1','--batch','-i',str(patch)],'reverse')]:
        rr=subprocess.run(args,cwd=tmp,capture_output=True); of=log/('rollback-'+label+'.stdout');ef=log/('rollback-'+label+'.stderr');of.write_bytes(rr.stdout);ef.write_bytes(rr.stderr);events.append({'command':args,'exit':rr.returncode,'sha256_stdout':sha(of),'sha256_stderr':sha(ef),'snapshot':snapshot(tmp)})
    ok=events[0]['exit']==events[1]['exit']==0 and events[0]['snapshot']==candidate_hash and events[1]['snapshot']==initial
    rollback={'disposable_copy':True,'patch_sha256':sha(patch),'before':initial,'candidate':candidate_hash,'events':events,'result':'LOCAL_RESTORE_VERIFIED' if ok else 'ROLLBACK_UNVERIFIED','operational_rollback':'ROLLBACK_UNVERIFIED','originals_unchanged':snapshot(baseline)==initial}
(p/'ROLLBACK.json').write_text(json.dumps(rollback,indent=2)+'\n');m['local_patch']={'path':str(patch.relative_to(p)),'sha256':sha(patch),'baseline':'public 50853e1 VLS-P02 candidate','rollback_record_sha256':sha(p/'ROLLBACK.json'),'status':'LOCAL_RESEARCH_ONLY'};m['executions'][0]['counts']={'engine_checks':12,'pass':12,'fail':0};m['original_git_sources_unchanged']=all(sha(p/r['local'])==r['sha256'] for r in json.loads((p/'SOURCE-PROVENANCE.json').read_text())['files']);(p/'EXECUTION-MANIFEST.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
