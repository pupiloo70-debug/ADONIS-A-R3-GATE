"""Receipt evaluation: verification derives from an explicit local observation, not flags."""
from verify_signature import canonical
def compare_receipt(claim, observed=None):
    if not observed:
        return {"status":"REPRODUCIBILITY_PENDING","verified":False}
    expected={"execution_mode","test_ids","results","input_hashes","environment_hash"}
    if not expected<=claim.keys() or not expected<=observed.keys():
        return {"status":"REPRODUCIBILITY_PENDING","verified":False}
    ids=observed["test_ids"]; results=observed["results"]
    if observed["execution_mode"]!="LOCAL_RERUN" or not ids or len(set(ids))!=len(ids) or set(results)!=set(ids):
        return {"status":"INVALID_OBSERVATION","verified":False}
    if any(type(v) is not bool for v in results.values()):return {"status":"INVALID_OBSERVATION","verified":False}
    if not observed["input_hashes"] or not observed["environment_hash"]:
        return {"status":"INVALID_OBSERVATION","verified":False}
    if any(canonical(claim[k])!=canonical(observed[k]) for k in expected):
        return {"status":"RERUN_MISMATCH","verified":False}
    count=sum(results.values())
    if type(claim.get("matched_count")) is not int or type(claim.get("total_entries")) is not int or claim["matched_count"]!=count or claim["total_entries"]!=len(ids):
        return {"status":"VERIFIED_COUNT_MISMATCH","verified":False}
    return {"status":"LOCAL_RERUN_MATCH" if count==len(ids) else "LOCAL_RERUN_FAILURES",
            "verified":count==len(ids),"clean_environment_attested":False,"external_r2_verified":False}
