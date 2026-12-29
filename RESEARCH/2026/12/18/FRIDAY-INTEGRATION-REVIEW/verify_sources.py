from pathlib import Path
import hashlib,json,subprocess
root=Path(__file__).parent
P='50853e15f13718c584b5b5bf82757bce27f29fd3'
R='adcdc065279b799c578b907312a47b6582367444'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
 b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
rows=[]
def add(local,remote,expected,repo='adonis-vos',ref=P):
 p=root/local; actual=blob(p); rows.append(dict(local=local,repo=repo,ref=ref,path=remote,git_blob_expected=expected,git_blob_actual=actual,sha256=sha(p),match=actual==expected)); assert actual==expected,(local,actual,expected)
prev='previous/recovered/original/'
for p,h in {'src/agents.mjs':'328b3e6f1916b2780fff9a1aa17327be8c1234f8','src/cli.mjs':'9ae64f4569db92453395b8085882cd0ccd83c279','src/engine.mjs':'43ad65aa1227fef66fd6e3ed7a939e32c7e0d089','src/project.mjs':'8e19946db317736679c270384937fce77dae9335','src/test.mjs':'1c9fbaf0bc24cf2718405cb1a82e082493aee9bc','src/p02-input-boundary.mjs':'c738dae941fc8d187f825852c65247f9098c51d4','tests/project.test.mjs':'de6c4d910931ad27f78ba7861651a0b5993ab0d2','tests/p02-input-boundary.test.mjs':'e5c1632d93663f6773e0d91a0d31ff7f4dd7cd05','examples/synthetic-project.json':'78e995025a254a42ee166f577762559f4fd07988'}.items():add(prev+p,p,h)
for p,h in {'ci/adonis-research-regression.yml':'21156bae48136703108d060b9ccf6b438f20ce10','ci/package.json':'88d3fae689269e3ad1d53a97c3d1dd85b254a7f7'}.items():add('previous/'+p,'.github/workflows/adonis-research-regression.yml' if p.endswith('yml') else 'package.json',h)
for d,fn in [('original','60d26e14e73c367efd37f928b21a6e81080727ae'),('candidate','ad95f806088613330d320dedf57d857cf74e0742')]:
 for p,h in {'recursive_policy.py':fn,'test_cutoff.py':'40c94ed08add9388c2854db298b5900dcafae077','test_invariants.py':'24f18bbadb66acebb0e0fd5480d0be2bdb41efe1','test_recursive_policy.py':'9b48e31277cb9f7db1b5874be72eb267984c28a7','probe_receipt.py':'bc3455789a10b1571fa04b72728d6bb4d98c1f02'}.items():add(f'previous/recovered/{d}/rti/{p}',f'research/2026-12-04-friday-regression/{d}/rti/{p}',h)
cag='research/0.3-integration-candidate/2026-12-11-cag-p02/'
for d,h in [('baseline','b7856d13ac2c119a29ce8e62389bb0260af9c5bd'),('candidate','7d53c027adc16242590b1240a6fb4e2929a7787d')]:
 for p,b in {'src/controller-accountability-gate.mjs':h,'src/p02-input-boundary.mjs':'c738dae941fc8d187f825852c65247f9098c51d4','tests/controller-accountability-gate.test.mjs':'a226d7fea10ef20fc3ed9e89ce3ff8da13c4cf01','tests/gap-contract.test.mjs':'d1d80e0b2b433c7b2ac0cc82df55b2539a20c397','tests/p02-isolation.test.mjs':'597b4ee972d590e59a1bd2a0548ecc7632a8effe'}.items():add(f'archived/cag/{d}/{p}',cag+d+'/'+p,b)
for p,h in {'EXECUTION-MANIFEST.json':'2a74a69691e26f257bec5840c80b3684c9f64aa3','predecessor/EXECUTION-MANIFEST.json':'bff47780b2564532c502144867bea0cccd034f7e'}.items():add('archived/cag/'+p,cag+p,h)
for d,b in [('root','fc72e7764fbb8f8d98645e99e886a59cb90951fb'),('baseline','b7856d13ac2c119a29ce8e62389bb0260af9c5bd'),('candidate','7d53c027adc16242590b1240a6fb4e2929a7787d'),('ld','7d53c027adc16242590b1240a6fb4e2929a7787d')]:
 add(f'source/{d}/controller-accountability-gate.mjs','src/controller-accountability-gate.mjs' if d=='root' else cag+('baseline' if d=='baseline' else 'candidate')+'/src/controller-accountability-gate.mjs',b)
 add(f'source/{d}/p02-input-boundary.mjs','research/2026-12-02-p02-ld-local-research/candidate/src/p02-input-boundary.mjs' if d=='ld' else 'src/p02-input-boundary.mjs','d6e971ef51445f9d4e90c5f51dfab550e8309ee5' if d=='ld' else 'c738dae941fc8d187f825852c65247f9098c51d4')
vls='research/0.3-integration-candidate/2026-12-13-vls-p02/'
for d,h in [('original','a5362b25eca251188d72d66eaca3a35431bc5464'),('candidate','525ebc43c156a188a3183533eaf946742d8a27d7')]:
 for p,b in {'litigation-support.mjs':h,'caselaw-validator.mjs':'6a866dd4667eeded532a83a1933a91c5c28f00fd','fixture.mjs':'de224d65947c412affe645f9359d83855380563c','issue-isolation.test.mjs':'1050b2fe83d4b2caff6fe1644e7b6ca4696c6b10','litigation-support.test.mjs':'ac703fea35ea7b5b810d9f9a790ec2ce7e4a8ff3','registry-isolation.test.mjs':'d1a6e50ce5a600479d6a0af9132033b0bd5ef2b0','validator.test.mjs':'8a686860fdae519743d2c3d62345521449ce21ff'}.items():add(f'archived/vls/VLS-P02-20261213/{d}/{p}',vls+d+'/'+p,b)
add('archived/vls/VLS-P02-20261213/EXECUTION-MANIFEST.json',vls+'EXECUTION-MANIFEST.json','d9f146788175f3c9b0ddf79e13cfda6565c93538')
for p,b in {'litigation-support.mjs':'525ebc43c156a188a3183533eaf946742d8a27d7','caselaw-validator.mjs':'6a866dd4667eeded532a83a1933a91c5c28f00fd','fixture.mjs':'de224d65947c412affe645f9359d83855380563c'}.items():add('source/vls/'+p,vls+'candidate/'+p,b)
for p,b in {'ADDENDUM-DESIGN-RECEIPT.json':'df3c96f260e359f03620e01eef7d0d7ee345e09c','ADDENDUM-REV-A-KO.md':'18ca36af1e52336ed7b363e8c286f9bb0184e2e9','DESIGN-RECEIPT.json':'b453f34e0d1f61b78a355d450621dfd5b3c7c46d','README-KO.md':'2faf0fdf0c80be1c65c67e05116e24da194e1774','RESEARCH-ADDENDUM-REV-A.json':'e21377797443e5b6eb28aa52744fd830c3221329','RESEARCH-SPEC.json':'9b60aaf44bda4475116c8ba41ab92814cc6d0a55','SHA256SUMS':'ae232e5937c4931dc748cee75e25289a39d1345a','SHA256SUMS-REV-A':'26b6e79a2b466a60ad8f21763d071bea1cb39a6f'}.items():add('archived/cw/'+p,'RESEARCH/2026/12/09/CONSCIENCE-WORLD-001/'+p,b,'ADONIS-A-R3-GATE',R)
(root/'SOURCE-PROVENANCE.json').write_text(json.dumps({'main':P,'method':'public Git blob ids from current tree and fetch_file; verified local bytes; SHA-1 blob distinct from SHA-256','files':rows},indent=2,ensure_ascii=False)+'\n')
print('verified',len(rows),'local files')
