"""Run this reviewed source in an isolated working directory.
Does not run arbitrary files named by manifest. No network calls in selected source.
"""
import argparse, hashlib, json, os, platform, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,cwd):
    env=os.environ.copy();env["PYTHONDONTWRITEBYTECODE"]="1";env.pop("PYTHONPATH",None)
    p=subprocess.run(cmd,cwd=cwd,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
    return p.returncode,p.stdout
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",required=True,help="new output directory outside candidate root");a=p.parse_args()
    out=Path(a.output).resolve()
    if out==ROOT or ROOT in out.parents:raise SystemExit("output must be outside source root")
    out.mkdir(parents=True,exist_ok=False)
    env={"python":sys.version,"platform":platform.platform(),"cryptography":version("cryptography"),"isolation":"fresh temporary directories, same preinstalled interpreter/environment; not clean-room or network sandbox"}
    start=datetime.now(timezone.utc).isoformat()
    names=["verify_signature.py","verify_bundle.py","accountability_tracker.py","execution_guard.py","run_research_tests.py","tests/test_candidate.py","JOINT-RESEARCH-SPEC.json","GOVERNANCE-LOCK.json","requirements.txt","source/bmc/bmc_reference_guard.py","source/bmc/run_bmc_tests.py","source/bmc/BMC-SYNTHETIC-FIXTURES-REV-A.json"]
    hashes={n:sha(ROOT/n) for n in names}
    with tempfile.TemporaryDirectory(prefix="rsi-review-") as t:
        work=Path(t);candidate=work/"candidate";candidate.mkdir()
        for n in names:
            src=ROOT/n; dst=candidate/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
        rc,log=run([sys.executable,"-B","-m","unittest","discover","-s","tests","-v"],candidate)
        (out/"candidate-unittest.log").write_text(log,encoding="utf-8")
        ids={}
        for line in log.splitlines():
            m=re.match(r"(test_\S+) \([^)]+\) \.\.\. (ok|FAIL|ERROR|skipped.*)$",line)
            if m:
                if m[1] in ids:raise RuntimeError("duplicate test id")
                ids[m[1]]=m[2]=="ok"
        match=re.search(r"Ran (\d+) tests? in ",log)
        count=int(match[1]) if match else 0
        passed=sum(ids.values());valid=rc==0 and count==len(ids) and count>0 and passed==count
        # Copy legacy runner and fixture to a different directory; original receipt not overwritten.
        baseline=work/"baseline";shutil.copytree(ROOT/"source/bmc",baseline)
        for line in (baseline/"SHA256SUMS-20261228-BMC-REV-A.txt").read_text().splitlines():
            h,n=line.split(maxsplit=1);assert sha(baseline/n)==h, n
        brc,blog=run([sys.executable,"-B","run_bmc_tests.py"],baseline)
        (out/"baseline-bmc.log").write_text(blog,encoding="utf-8")
        legacy=json.loads((baseline/"BMC-SYNTHETIC-TEST-RECEIPT-REV-A.json").read_text())
        (out/"baseline-bmc-rerun-receipt.json").write_text(json.dumps({"note":"Fresh local rerun; legacy runner's record_date is original source date, not this run date.","actual_run_utc":start,"legacy_runner_result":legacy},ensure_ascii=False,indent=2)+"\n")
        bvalid=brc==0 and legacy["cases"]==24 and legacy["passed"]==24 and legacy["failed"]==0
    receipt={"schema":"DOT-LOCAL-REGRESSION-RECEIPT/1.0","started_utc":start,"finished_utc":datetime.now(timezone.utc).isoformat(),"environment":env,
      "environment_hash":hashlib.sha256(json.dumps(env,sort_keys=True).encode()).hexdigest(),"execution_mode":"LOCAL_RERUN","test_ids":list(ids),"results":ids,
      "matched_count":passed,"total_entries":count,"candidate_pass":valid,"candidate_exit_code":rc,
      "baseline_cases":legacy["cases"],"baseline_passed":legacy["passed"],"baseline_failed":legacy["failed"],"baseline_exit_code":brc,"baseline_pass":bvalid,
      "input_hashes":hashes,"log_hashes":{p.name:sha(p) for p in out.iterdir()},"external_r2_verified":False,"clean_environment_attested":False,"actual_r3_authentication":False,
      "centralcore_integrated":False,"operational_deployment":False,"new_rule_adopted":False}
    (out/"EXECUTION-MANIFEST.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"candidate":f"{passed}/{count}","baseline":f"{legacy['passed']}/{legacy['cases']}","success":valid and bvalid}))
    return 0 if valid and bvalid else 1
if __name__=="__main__":raise SystemExit(main())
