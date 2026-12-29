from pathlib import Path
import subprocess,hashlib,json,os,platform,datetime,re,sys
p=Path(__file__).resolve().parent
sha=lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
log=p/'logs'; log.mkdir(exist_ok=True)
prov=json.loads((p/'SOURCE-PROVENANCE.json').read_text())
assert all(sha(p/r['local'])==r['sha256'] for r in prov['files'])
for folder,check in [('previous','SHA256SUMS.txt'),('archived/cag','SHA256SUMS'),('archived/vls/VLS-P02-20261213','SHA256SUMS'),('archived/cw','SHA256SUMS-REV-A'),('archived/ci','SHA256SUMS')]:
 r=subprocess.run(['sha256sum','-c',check],cwd=p/folder,capture_output=True,check=True); (log/(folder.replace('/','-')+'-integrity.txt')).write_bytes(r.stdout)
results=[]
def run(name,cwd,cmd,inputs):
 sources={str(f.relative_to(p)):sha(f) for f in sorted(set(inputs)) if f.is_file()}
 command={'cwd':str(cwd.relative_to(p)),'argv':cmd}; cf=log/(name+'.command.json');cf.write_text(json.dumps(command,indent=2)+'\n')
 before=datetime.datetime.now(datetime.timezone.utc).isoformat(); e=dict(os.environ,PYTHONDONTWRITEBYTECODE='1');r=subprocess.run(cmd,cwd=cwd,env=e,capture_output=True,timeout=60); after=datetime.datetime.now(datetime.timezone.utc).isoformat()
 of=log/(name+'.stdout');ef=log/(name+'.stderr');of.write_bytes(r.stdout);ef.write_bytes(r.stderr);txt=(r.stdout+r.stderr).decode(errors='replace')
 counts={k:int(v) for k,v in re.findall(r'^# (tests|pass|fail|skipped) (\d+)',txt,re.M)}; m=re.search(r'Ran (\d+) tests?',txt);f=re.search(r'FAILED \(failures=(\d+)(?:, errors=(\d+))?\)',txt)
 if m: counts={'tests':int(m[1]),'fail':int(f[1])+int(f[2] or 0) if f else 0,'pass':int(m[1])-(int(f[1])+int(f[2] or 0) if f else 0)}
 if name=='probes':
  z=json.loads(r.stdout);counts={'tests':len(z),'pass':sum(bool(x['pass']) for x in z),'fail':sum(not x['pass'] for x in z)}
 entry=dict(name=name,command=command,command_sha256=sha(cf),start=before,end=after,exit=r.returncode,counts=counts,inputs_sha256=sources,stdout_sha256=sha(of),stderr_sha256=sha(ef),sources_unchanged=all(sha(p/k)==v for k,v in sources.items()));results.append(entry);print(name,r.returncode,counts,flush=True)
 return entry
core=p/'previous/recovered/original'; core_inputs=list((core/'src').glob('*.mjs'))+list((core/'examples').glob('*.json'))
run('engine',core,['node','src/test.mjs'],core_inputs)
run('core24',core,['node','--test','tests/project.test.mjs'],core_inputs+[core/'tests/project.test.mjs'])
run('root-p02',core,['node','--test','tests/p02-input-boundary.test.mjs'],core_inputs+[core/'tests/p02-input-boundary.test.mjs'])
for d in ['original','candidate']:
 q=p/f'previous/recovered/{d}/rti';run('rti-'+d,q,['python','-m','unittest','discover','-v'],list(q.glob('*.py')));run('rti-receipt-'+d,q,['python','probe_receipt.py'],list(q.glob('*.py')))
for d in ['baseline','candidate']:
 q=p/f'archived/cag/{d}';inputs=list(q.glob('src/*.mjs'))+list(q.glob('tests/*.mjs'));run('cag-'+d+'-regression',q,['node','--test','tests/controller-accountability-gate.test.mjs','tests/gap-contract.test.mjs'],inputs);run('cag-'+d+'-isolation',q,['node','--test','tests/p02-isolation.test.mjs'],inputs)
for d in ['original','candidate']:
 q=p/f'archived/vls/VLS-P02-20261213/{d}';inputs=list(q.glob('*.mjs'));run('vls-'+d+'-regression',q,['node','--test','litigation-support.test.mjs','registry-isolation.test.mjs','validator.test.mjs'],inputs);run('vls-'+d+'-isolation',q,['node','--test','issue-isolation.test.mjs'],inputs)
run('probes',p,['node','probe.mjs'],[p/'probe.mjs']+list((p/'source').rglob('*.mjs'))+core_inputs)
manifest={'date_kst':'2026-12-18','main_commit':prov['main'],'environment':{'platform':platform.platform(),'python':sys.version,'node':subprocess.check_output(['node','--version'],text=True).strip()},'prior_run_manifest':{'path':'previous/EXECUTION-MANIFEST.json','sha256':sha(p/'previous/EXECUTION-MANIFEST.json'),'role':'prior Friday audit; actual archived bytes, not assertion of full execution chain'},'executions':results,'original_git_sources_unchanged':all(sha(p/r['local'])==r['sha256'] for r in prov['files']),'actual_R2_independent_review':False,'prior_results_counted_as_new':False,'score':None,'total_score':None,'release_approved':False,'default_path_connected':False,'github_write':False,'private_data_used':False}
(p/'EXECUTION-MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
