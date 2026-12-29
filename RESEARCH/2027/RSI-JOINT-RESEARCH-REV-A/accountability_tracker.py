"""Synthetic, non-enforcement reference; no medical or legal findings.
Every output is a research state, not a decision, adjudication, or remedy order.
"""
from verify_signature import canonical
import hashlib
from datetime import datetime

TRACKS={"CAUSALITY","EVIDENCE","AUTHORITY","REMEDY","PREVENTION"}
STATUS={"UNRESOLVED","ESTABLISHED_IN_FIXTURE","REFUTED_IN_FIXTURE"}
ACCESS={"PUBLIC","REDACTED_AVAILABLE","PRIVATE_HELD_HASH_COMMITTED","DISPUTED_EXISTENCE","VERIFIED_ABSENT","NONRESPONSE","PARTIAL","DENIED","REPORTED_ABSENT","UNKNOWN"}
def research_state(s, witnessed=()):
    """witnessed contains facts supplied by the local synthetic test oracle, NOT JSON flags.
    Adapters to real independent evidence are not implemented."""
    if s.get("scope")!="SYNTHETIC_ONLY":raise ValueError("NO_REAL_CASE_INPUT")
    facts=set(witnessed)
    cause=s.get("causality_status","UNRESOLVED")
    if cause not in STATUS:raise ValueError("INVALID_CAUSALITY")
    if cause!="UNRESOLVED" and "causality_evidence_checked" not in facts:cause="UNRESOLVED"
    access=s.get("access_status","UNKNOWN")
    if access not in ACCESS:raise ValueError("INVALID_ACCESS")
    if access=="VERIFIED_ABSENT" and "absence_independently_checked" not in facts:access="REPORTED_ABSENT"
    if access=="PRIVATE_HELD_HASH_COMMITTED" and "commitment_checked" not in facts:access="DISPUTED_EXISTENCE"
    evidence_closed={"source_review_complete","preservation_review_complete","counterevidence_preserved"}<=facts
    duty_proven={"duty_scope_checked","violation_independently_checked","independent_review_completed"}<=facts
    remedy_complete=duty_proven and {"lawful_remedy_record_checked","implementation_evidence_checked","scope_met_checked","victim_access_and_response_opportunity","counterevidence_preserved"}<=facts
    prevention_complete={"preventive_measure_checked","followup_independently_checked"}<=facts
    gap="REMEDY_VERIFIED_IN_FIXTURE" if remedy_complete else ("ACCOUNTABILITY_GAP_OPEN" if duty_proven else "VERIFICATION_OPEN")
    route="MONITOR_REMEDY" if remedy_complete else ("AUTHORIZED_REMEDY_REVIEW" if duty_proven else "EVIDENCE_REVIEW")
    recovery_gate={"benefit_independently_checked","unlawfulness_independently_checked","obstruction_link_independently_checked","competent_process_checked","amount_independently_checked"}
    amount=s.get("amount_minor_units")
    amount_ok=type(amount) is int and amount>=0 and recovery_gate<=facts
    # Numeric value is only synthetic informational output; never an award/seizure.
    return {
      "scope":"SYNTHETIC_ONLY","causality_status":cause,"access_status":access,
      "evidence_gap_preserved":not evidence_closed,"evidence_review_open":not evidence_closed,
      "gap_status":gap,"route":route,"remedy_track_complete":remedy_complete,
      "prevention_track_complete":prevention_complete,
      "all_tracks_closed":False, # no global closure in this candidate
      "victim_origin_preserved":True,"counterevidence_and_dissent_preserved":True,
      "automatic_guilt":False,"automatic_immunity":False,"enforcement_executed":False,
      "total_score":None,"recoverable_amount_minor_units":amount if amount_ok else None,
      "recovery_route":"AUTHORIZED_RECOVERY_REVIEW" if amount_ok else "EVIDENCE_REVIEW",
      "access_obstruction_review_requested":s.get("commitment_refused") is True,
      "actual_obstruction_established":False,
      "r3_final_release_authority":True,"centralcore_integration":"HOLD",
      "real_world_evidence_verified":False,"actual_liability_determined":False
    }

def _hash(obj):return hashlib.sha256(canonical(obj)).hexdigest()
def _time(s):
    d=datetime.fromisoformat(s)
    if d.tzinfo is None:raise ValueError("TIMEZONE_REQUIRED")
    return d

def append_receipt(chain,root_obligation_id,first_unfulfilled_timestamp,event_timestamp,event):
    """Pure candidate ledger function; user maintains previous externally pinned head.
    It provides tamper evidence, not proof of real-world events."""
    if not root_obligation_id or not isinstance(root_obligation_id,str):raise ValueError("ROOT_ID_REQUIRED")
    first=_time(first_unfulfilled_timestamp); at=_time(event_timestamp)
    if at<first:raise ValueError("TIME_ORDER")
    if chain:
        prev=chain[-1]
        if prev["root_obligation_id"]!=root_obligation_id or prev["first_unfulfilled_timestamp"]!=first_unfulfilled_timestamp:
            raise ValueError("GAP_RESET_REJECTED")
        if at<_time(prev["event_timestamp"]):raise ValueError("TIME_ORDER")
    body={"root_obligation_id":root_obligation_id,"first_unfulfilled_timestamp":first_unfulfilled_timestamp,
          "event_timestamp":event_timestamp,"sequence":len(chain)+1,"prev_hash":chain[-1]["hash"] if chain else None,
          "event":event}
    return [*chain,{**body,"hash":_hash(body)}]

def verify_chain(chain, pinned_length, pinned_head):
    if type(pinned_length) is not int or pinned_length<1 or len(chain)<pinned_length:return False
    try:
        rebuilt=[]
        for r in chain:
            rebuilt=append_receipt(rebuilt,r["root_obligation_id"],r["first_unfulfilled_timestamp"],r["event_timestamp"],r["event"])
            if rebuilt[-1]!=r:return False
        return rebuilt[pinned_length-1]["hash"]==pinned_head
    except (ValueError,KeyError,TypeError):return False

def compare_nodes(a,b):
    return {"independent_result_disagreement":canonical(a)!=canonical(b),
            "fact_established_by_agreement":False,"both_results_preserved":True}

def consent_review(s, witnessed=()):
    if s.get("scope")!="SYNTHETIC_ONLY":raise ValueError("NO_REAL_CASE_INPUT")
    facts=set(witnessed)
    if s.get("private_raw_disclosed") is not False:
        return {"status":"PRIVATE_DISCLOSURE_BLOCKED","reuse_allowed_in_fixture":False}
    allowed=s.get("consented_purposes")
    requested=s.get("requested_purpose")
    valid=type(allowed) is list and all(type(x) is str for x in allowed) and type(requested) is str and requested in allowed
    ok=valid and {"consent_source_checked","scope_checked","redacted_view_checked","revocation_status_checked"}<=facts and s.get("consent_revoked") is False
    return {"status":"SYNTHETIC_SCOPE_MATCH" if ok else "CONSENT_REVIEW_PENDING","reuse_allowed_in_fixture":ok}

def gap_followup(chain, pinned_length, pinned_head, now, threshold_days):
    """Illustrative follow-up suggestion; threshold is caller-selected, never immunity."""
    if not verify_chain(chain,pinned_length,pinned_head):return {"status":"CHAIN_REVIEW_REQUIRED","request_only":True}
    if type(threshold_days) is not int or threshold_days<1:raise ValueError("INVALID_THRESHOLD")
    elapsed=(_time(now)-_time(chain[0]["first_unfulfilled_timestamp"])).total_seconds()
    if elapsed<0:raise ValueError("TIME_ORDER")
    return {"status":"INDEPENDENT_REVIEW_REQUEST_SUGGESTED" if elapsed>=threshold_days*86400 else "GAP_TRACKING_OPEN","elapsed_days":int(elapsed//86400),"request_only":True,"automatic_action":False}
