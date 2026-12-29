import pathlib,hashlib,subprocess,json,platform,sys,os
root=pathlib.Path(__file__).parent
base=root/'recovered'; logs=root/'logs'; logs.mkdir(exist_ok=True)
# Pinned blob IDs retrieved from GitHub tree for current main.
original={'src/agents.mjs':'328b3e6f1916b2780fff9a1aa17327be8c1234f8','src/engine.mjs':'43ad65aa1227fef66fd6e3ed7a939e32c7e0d089','src/project.mjs':'8e19946db317736679c270384937fce77dae9335','src/test.mjs':'1c9fbaf0bc24cf2718405cb1a82e082493aee9bc','src/cli.mjs':'9ae64f4569db92453395b8085882cd0ccd83c279','src/p02-input-boundary.mjs':'c738dae941fc8d187f825852c65247f9098c51d4','tests/project.test.mjs':'de6c4d910931ad27f78ba7861651a0b5993ab0d2','examples/synthetic-project.json':'78e995025a254a42ee166f577762559f4fd07988','tests/p02-input-boundary.test.mjs':'e5c1632d93663f6773e0d91a0d31ff7f4dd7cd05','tests/core-new.test.mjs':'5394f39924f4c492e8db117274b05a3c8560e2c7','tests/p02-conflicts.test.mjs':'ea0bde3d07042e29d5b588065ff23ce1109d1785','tests/p02-privacy.test.mjs':'570e8862cffc5fcb05ac09b70e7aa7318380cbe1','rti/recursive_policy.py':'60d26e14e73c367efd37f928b21a6e81080727ae','rti/test_recursive_policy.py':'9b48e31277cb9f7db1b5874be72eb267984c28a7','rti/test_cutoff.py':'40c94ed08add9388c2854db298b5900dcafae077','rti/test_invariants.py':'24f18bbadb66acebb0e0fd5480d0be2bdb41efe1','rti/probe_receipt.py':'bc3455789a10b1571fa04b72728d6bb4d98c1f02'}
candidate={k:v for k,v in original.items() if k.startswith('rti/') or k.startswith('tests/p02') or k=='src/p02-input-boundary.mjs'};candidate.update({'rti/recursive_policy.py':'ad95f806088613330d320dedf57d857cf74e0742','src/p02-input-boundary.mjs':'233cf82c95122ed1d31af9757b8d65017cbf9713'})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def inventory():
 res={}
 for label,items in [('original',original),('candidate',candidate)]:
  for k,v in items.items():
   p=base/label/k; a=blob(p); assert a==v,(p,a,v)
   public=k if label=='original' and (k.startswith('src/') or k in ('tests/project.test.mjs','tests/p02-input-boundary.test.mjs','examples/synthetic-project.json')) else 'research/2026-12-04-friday-regression/'+label+'/'+k
   res[label+'/'+k]={'git_blob_expected':v,'git_blob_actual':a,'sha256':sha(p),'public_path':public}
 return res
before=inventory();runs=[]
def run(name,label,subdir,cmd):
 d=base/label/subdir; env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'};p=subprocess.run(cmd,cwd=d,env=env,capture_output=True,timeout=60);out=logs/(name+'.stdout');err=logs/(name+'.stderr');out.write_bytes(p.stdout);err.write_bytes(p.stderr);runs.append({'name':name,'cwd':str(d.relative_to(root)),'command':cmd,'exit_code':p.returncode,'stdout':str(out.relative_to(root)),'stdout_sha256':sha(out),'stderr':str(err.relative_to(root)),'stderr_sha256':sha(err)});print(name,p.returncode,(p.stdout+p.stderr).decode(errors='replace').splitlines()[-10:])
run('engine','original','',['node','src/test.mjs'])
run('core24','original','',['node','--test','tests/project.test.mjs'])
run('core-synthetic4','original','',['node','--test','tests/core-new.test.mjs'])
for label in ['original','candidate']:
 run(label+'-p02',''+label,'',['node','--test','tests/p02-input-boundary.test.mjs','tests/p02-conflicts.test.mjs','tests/p02-privacy.test.mjs'])
 run(label+'-rti',label,'rti',['python','-m','unittest','-v','test_recursive_policy','test_cutoff','test_invariants'])
 run(label+'-receipt-probe',label,'rti',['python','probe_receipt.py'])
after=inventory(); assert before==after
manifest={'date_kst':'2026-12-11','main_sha':'672629dd05df7e888398d11adf1f5c24b1cead68','ci_run_sha':'52b4791a95eb81060abd41780bf456dbddc47352','ci_run_id':45726358200,'ci_run_url':'https://github.com/pupiloo70-debug/adonis-vos/actions/runs/45726358200','ci_run_date_utc':'2026-11-26T00:06:48Z','ci_job_id':139597112571,'ci_log_counts':{'gate':16,'p02':11,'npm_node':51,'duplicates':27,'failures':0,'skips':0},'environment':{'platform':platform.platform(),'python':sys.version,'node':subprocess.check_output(['node','-v'],text=True).strip()},'source_acquisition':'Prior public synthetic ZIP byte-matched against pinned GitHub tree; cli, fixture, project tests fetched and reconstructed then blob-verified. No full git checkout: DNS failure. Prior outputs not reused as fresh results.','files':before,'runs':runs,'original_unchanged':before==after,'local_patch_applied':False,'unverified_this_run':['correction.3 Python132 and Bridge14','correction.4 guard68','integration v1/v2 and independent audits','P02 full bridge local reproduction','authenticated independent receipt/replay protection','large input splitting and reassembly','full default npm test at latest main','independent human audit','0.3 default-path integration and rollback'],'decision_boundaries':{'score':None,'total_score':None,'AX_01_10':'PRESERVE','civic_trace':'0.4.5','civic_trace_046':'R3_RELEASE_NOT_APPROVED','r3_final_authority':True,'github_mutation':False,'release':False}}
(root/'EXECUTION-MANIFEST.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
