"""Read-only exact manifest verifier; never runs code from an untrusted bundle."""
import argparse, hashlib, json, os, re, stat
from pathlib import Path, PurePosixPath

LOCK={
 "axioms":"AX-01..AX-10_UNCHANGED","centralcore_active":"0.2",
 "centralcore_0.3_integration":"HOLD","civic_trace_active":"0.4.5",
 "civic_trace_0.4.6":"HOLD","total_score":None,"constitutional_change":False,
 "automatic_guilt":False,"automatic_immunity":False,"automatic_enforcement":False,
 "benefit_from_obstruction":False,"r3_final_release_authority":True,
 "multi_ai_agreement_is_factual_proof":False,
 "harmful_execution_refusal_preserved":True,"lp728_origin_preserved":True,
 "no_new_rule_adopted":True
}
MAX_FILE=32*1024*1024
MAX_ENTRIES=2048
def json_load(path):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError("DUPLICATE_JSON_KEY")
            out[k]=v
        return out
    def reject(x): raise ValueError("NON_FINITE")
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=pairs,parse_constant=reject)

def digest(path):
    if path.stat().st_size>MAX_FILE: raise ValueError("FILE_TOO_LARGE")
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(65536),b""):h.update(b)
    return h.hexdigest()

def safe_rel(name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*",name):
        raise ValueError("PATH_TRAVERSAL_OR_UNSUPPORTED_NAME")
    parts=PurePosixPath(name).parts
    if any(x in (".","..") for x in name.split("/")) or any(x.endswith(".") for x in parts):
        raise ValueError("PATH_TRAVERSAL")
    # Reserved device names are not portable to Windows.
    if any(x.split(".")[0].upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))} for x in parts):
        raise ValueError("RESERVED_PATH")
    return parts

def tree_files(root):
    if root.is_symlink() or not root.is_dir(): raise ValueError("INVALID_ROOT")
    found=set(); folded=set()
    for base,dirs,files in os.walk(root,followlinks=False):
        for name in dirs+files:
            p=Path(base)/name
            rel=p.relative_to(root).as_posix()
            safe_rel(rel)
            if rel.casefold() in folded: raise ValueError("CASE_COLLISION")
            folded.add(rel.casefold())
            mode=p.lstat().st_mode
            if stat.S_ISLNK(mode): raise ValueError("SYMLINK_REJECTED")
            if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)): raise ValueError("NON_REGULAR_FILE")
            if stat.S_ISREG(mode):
                found.add(rel)
                if len(found)>MAX_ENTRIES+2: raise ValueError("TOO_MANY_FILES")
    return found

def read_manifest(root):
    manifest=root/"SHA256SUMS"
    if not manifest.is_file(): raise ValueError("MISSING_MANIFEST")
    if manifest.stat().st_size>MAX_FILE: raise ValueError("MANIFEST_TOO_LARGE")
    entries={}; folded=set()
    for line in manifest.read_text(encoding="ascii").splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  (.+)",line)
        if not m: raise ValueError("MALFORMED_MANIFEST")
        h,name=m.groups();safe_rel(name)
        if name in ("SHA256SUMS","BUNDLE-SIGNATURE.json") or name.casefold() in folded:
            raise ValueError("DUPLICATE_OR_RESERVED_ENTRY")
        entries[name]=h;folded.add(name.casefold())
        if len(entries)>MAX_ENTRIES: raise ValueError("TOO_MANY_ENTRIES")
    if not entries: raise ValueError("EMPTY_MANIFEST")
    return entries

def verify(root, trusted_public_key=None):
    root=Path(root)
    out={"status":"INVALID","integrity_verified":False,"signature_verified":False,
         "actual_r3_identity_verified":False,"execution_verified":False,
         "independent_r2_review_completed":False,"centralcore_integrated":False,
         "release_authorized":False,"new_rule_adopted":False,"matched_count":0,"total_entries":0,
         "automatic_guilt":False,"automatic_immunity":False,"enforcement_executed":False,"total_score":None}
    try:
        found=tree_files(root); entries=read_manifest(root);out["total_entries"]=len(entries)
        if set(entries)!=found-{"SHA256SUMS","BUNDLE-SIGNATURE.json"}:raise ValueError("FILE_SET_MISMATCH")
        errors=[]
        for n,h in entries.items():
            if digest(root/n)==h:out["matched_count"]+=1
            else:errors.append(n)
        if errors:raise ValueError("DIGEST_MISMATCH:"+",".join(errors))
        lock=json_load(root/"GOVERNANCE-LOCK.json")
        # Exact type-sensitive comparison; bool == int in Python is unsafe.
        if json.dumps(lock,sort_keys=True)!=json.dumps(LOCK,sort_keys=True):raise ValueError("GOVERNANCE_LOCK_MISMATCH")
        spec=json_load(root/"JOINT-RESEARCH-SPEC.json")
        if spec.get("status")!="CANDIDATE_NOT_ADOPTED" or spec.get("scope")!="SYNTHETIC_ONLY":raise ValueError("SCOPE_MISMATCH")
        if spec.get("hosted_account_required_for_verification") is not False:raise ValueError("HOSTED_ACCOUNT_DEPENDENCY")
        if spec.get("private_raw_disclosed") is not False:raise ValueError("PRIVATE_RAW_DISCLOSURE_OR_UNKNOWN")
        out["integrity_verified"]=True
        out["manifest_sha256"]=digest(root/"SHA256SUMS")
        out["status"]="INTEGRITY_ONLY_AUTHENTICITY_PENDING"
        if "BUNDLE-SIGNATURE.json" in found:
            if trusted_public_key is None:
                out["status"]="SIGNATURE_PRESENT_UNTRUSTED"
            else:
                from verify_signature import verify as verify_sig, fingerprint
                sig=json_load(root/"BUNDLE-SIGNATURE.json")
                payload={"manifest_sha256":out["manifest_sha256"],"scope":"SYNTHETIC_RESEARCH_ONLY","key_fingerprint":fingerprint(trusted_public_key)}
                if sig.get("payload")!=payload or not verify_sig(trusted_public_key,sig.get("signature"),"SGP-RSI-BUNDLE-V1",payload):
                    raise ValueError("INVALID_SIGNATURE")
                out["signature_verified"]=True
                out["status"]="INTEGRITY_AND_PINNED_SIGNATURE_ONLY"
        elif trusted_public_key is not None:raise ValueError("SIGNATURE_REQUIRED")
        return out
    except (ValueError,OSError,KeyError,TypeError,ImportError,UnicodeError) as e:
        out["status"]="INVALID";out["error"]=str(e);return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",nargs="?",default=".")
    p.add_argument("--trusted-public-key-hex",help="externally verified raw Ed25519 public key; never supplied by bundle")
    a=p.parse_args()
    try:key=bytes.fromhex(a.trusted_public_key_hex) if a.trusted_public_key_hex else None
    except ValueError:p.error("invalid public key hex")
    r=verify(a.directory,key);print(json.dumps(r,ensure_ascii=False,indent=2))
    # Exit 2 means byte integrity only / trust pending; 0 means signature+integrity, NOT execution.
    return 1 if r["status"]=="INVALID" else (0 if r["signature_verified"] else 2)
if __name__=="__main__":raise SystemExit(main())
