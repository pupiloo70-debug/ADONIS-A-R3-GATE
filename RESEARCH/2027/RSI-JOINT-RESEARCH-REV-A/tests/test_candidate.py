import base64,copy,hashlib,json,tempfile,unittest
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from verify_bundle import verify, LOCK, digest
from verify_signature import fingerprint, signed_bytes, verify as sigverify, verify_lineage
from accountability_tracker import research_state, append_receipt, verify_chain, compare_nodes, consent_review, gap_followup
from execution_guard import compare_receipt

def raw(key):return key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
def sign(key,domain,p):return base64.b64encode(key.sign(signed_bytes(domain,p))).decode()
def manifest(root):
    (root/"SHA256SUMS").write_text("".join(f"{digest(p)}  {p.relative_to(root).as_posix()}\n" for p in sorted(root.rglob("*")) if p.is_file() and p.name not in ("SHA256SUMS","BUNDLE-SIGNATURE.json")),encoding="ascii")
def dump(p,x):p.write_text(json.dumps(x),encoding="utf-8")
class BundleTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name)
        dump(self.root/"GOVERNANCE-LOCK.json",LOCK)
        self.spec={"scope":"SYNTHETIC_ONLY","status":"CANDIDATE_NOT_ADOPTED","hosted_account_required_for_verification":False,"private_raw_disclosed":False}
        dump(self.root/"JOINT-RESEARCH-SPEC.json",self.spec)
        (self.root/"payload.txt").write_text("synthetic fixture")
        manifest(self.root)
    def change(self,key,val):
        self.spec[key]=val;dump(self.root/"JOINT-RESEARCH-SPEC.json",self.spec);manifest(self.root)
    def signed(self,key,override=None):
        pub=raw(key); p={"manifest_sha256":digest(self.root/"SHA256SUMS"),"scope":"SYNTHETIC_RESEARCH_ONLY","key_fingerprint":fingerprint(pub)}
        dump(self.root/"BUNDLE-SIGNATURE.json",{"payload":p,"signature":override or sign(key,"SGP-RSI-BUNDLE-V1",p)})
        return pub
    def test_01_unsigned_integrity_only(self):
        r=verify(self.root);self.assertTrue(r["integrity_verified"]);self.assertFalse(r["actual_r3_identity_verified"]);self.assertFalse(r["execution_verified"])
    def test_02_valid_signature(self):
        k=Ed25519PrivateKey.generate();r=verify(self.root,self.signed(k));self.assertTrue(r["signature_verified"]);self.assertFalse(r["release_authorized"])
    def test_03_fake_signature(self):
        k=Ed25519PrivateKey.generate();r=verify(self.root,self.signed(k,base64.b64encode(b"x"*64).decode()));self.assertEqual(r["error"],"INVALID_SIGNATURE")
    def test_04_wrong_external_key(self):
        self.signed(Ed25519PrivateKey.generate());self.assertEqual(verify(self.root,raw(Ed25519PrivateKey.generate()))["status"],"INVALID")
    def test_05_self_supplied_signature_not_trusted(self):
        self.signed(Ed25519PrivateKey.generate());self.assertEqual(verify(self.root)["status"],"SIGNATURE_PRESENT_UNTRUSTED")
    def test_06_signed_payload_tamper(self):
        k=Ed25519PrivateKey.generate();p=self.signed(k)
        (self.root/"payload.txt").write_text("changed");manifest(self.root)
        self.assertEqual(verify(self.root,p)["status"],"INVALID")
    def test_07_empty_manifest(self):
        (self.root/"SHA256SUMS").write_text("");self.assertEqual(verify(self.root)["error"],"EMPTY_MANIFEST")
    def test_08_parent_traversal(self):
        (self.root/"SHA256SUMS").write_text("0"*64+"  ../evil\n");self.assertIn("PATH_TRAVERSAL",verify(self.root)["error"])
    def test_09_absolute_path(self):
        (self.root/"SHA256SUMS").write_text("0"*64+"  /tmp/evil\n");self.assertIn("PATH_TRAVERSAL",verify(self.root)["error"])
    def test_10_symlink(self):
        (self.root/"link").symlink_to(self.root/"payload.txt");self.assertEqual(verify(self.root)["error"],"SYMLINK_REJECTED")
    def test_11_directory_symlink(self):
        (self.root/"link").symlink_to(self.root.parent,target_is_directory=True);self.assertEqual(verify(self.root)["error"],"SYMLINK_REJECTED")
    def test_12_unlisted_file(self):
        (self.root/"unlisted").touch();self.assertEqual(verify(self.root)["error"],"FILE_SET_MISMATCH")
    def test_13_missing_file(self):
        (self.root/"payload.txt").unlink();self.assertEqual(verify(self.root)["error"],"FILE_SET_MISMATCH")
    def test_14_modified_bytes(self):
        (self.root/"payload.txt").write_text("bad");self.assertIn("DIGEST_MISMATCH",verify(self.root)["error"])
    def test_15_duplicate_manifest(self):
        p=self.root/"SHA256SUMS";p.write_text(p.read_text()+p.read_text().splitlines()[0]+"\n");self.assertEqual(verify(self.root)["error"],"DUPLICATE_OR_RESERVED_ENTRY")
    def test_16_lock_removed(self):
        d=dict(LOCK);d.pop("r3_final_release_authority");dump(self.root/"GOVERNANCE-LOCK.json",d);manifest(self.root);self.assertEqual(verify(self.root)["error"],"GOVERNANCE_LOCK_MISMATCH")
    def test_17_lock_type_confusion(self):
        d=dict(LOCK,constitutional_change=0);dump(self.root/"GOVERNANCE-LOCK.json",d);manifest(self.root);self.assertEqual(verify(self.root)["error"],"GOVERNANCE_LOCK_MISMATCH")
    def test_18_hosted_dependency(self):
        self.change("hosted_account_required_for_verification",True);self.assertEqual(verify(self.root)["error"],"HOSTED_ACCOUNT_DEPENDENCY")
    def test_19_private_disclosure(self):
        self.change("private_raw_disclosed",True);self.assertIn("PRIVATE_RAW",verify(self.root)["error"])
    def test_20_new_rule_promotion(self):
        self.change("status","APPROVED");self.assertEqual(verify(self.root)["error"],"SCOPE_MISMATCH")
    def test_21_case_collision(self):
        (self.root/"PAYLOAD.txt").touch();self.assertEqual(verify(self.root)["error"],"CASE_COLLISION")
    def test_22_duplicate_json(self):
        (self.root/"JOINT-RESEARCH-SPEC.json").write_text('{"scope":"SYNTHETIC_ONLY","scope":"REAL"}');manifest(self.root);self.assertEqual(verify(self.root)["error"],"DUPLICATE_JSON_KEY")
    def test_23_consensus_no_promotion(self):
        a=verify(self.root);self.change("ai_agreement",999);b=verify(self.root);self.assertEqual(a["status"],b["status"]);self.assertFalse(b["execution_verified"])
    def test_24_manifest_self_entry(self):
        p=self.root/"SHA256SUMS";p.write_text(p.read_text()+"0"*64+"  SHA256SUMS\n");self.assertEqual(verify(self.root)["error"],"DUPLICATE_OR_RESERVED_ENTRY")
    def test_25_missing_required_signature(self):
        self.assertEqual(verify(self.root,raw(Ed25519PrivateKey.generate()))["error"],"SIGNATURE_REQUIRED")

class LineageTests(unittest.TestCase):
    def setUp(self):
        self.k=Ed25519PrivateKey.generate();self.n=Ed25519PrivateKey.generate()
        self.p={"sequence":1,"previous_fingerprint":fingerprint(raw(self.k)),"next_public_key_hex":raw(self.n).hex(),"scope":"SYNTHETIC_RESEARCH_KEY_ROTATION"}
        self.chain=[{"payload":self.p,"signature":sign(self.k,"SGP-RSI-ROTATION-V1",self.p)}]
    def test_26_valid_rotation(self):
        self.assertEqual(verify_lineage(raw(self.k),self.chain,fingerprint(raw(self.n)),1),raw(self.n))
    def test_27_invalid_rotation(self):
        self.p["scope"]="R3_RELEASE";self.assertRaises(ValueError,verify_lineage,raw(self.k),self.chain,fingerprint(raw(self.n)),1)
    def test_28_tip_rollback(self):
        self.assertRaises(ValueError,verify_lineage,raw(self.k),[],fingerprint(raw(self.n)),1)
    def test_29_revoked_tip(self):
        self.assertRaises(ValueError,verify_lineage,raw(self.k),self.chain,fingerprint(raw(self.n)),1,[fingerprint(raw(self.n))])
    def test_30_cross_domain_signature(self):
        self.assertFalse(sigverify(raw(self.k),self.chain[0]["signature"],"SGP-RSI-BUNDLE-V1",self.p))

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.obs={"execution_mode":"LOCAL_RERUN","test_ids":["x","y"],"results":{"x":True,"y":True},"input_hashes":{"fixture":"a"*64},"environment_hash":"b"*64}
        self.claim={**self.obs,"matched_count":2,"total_entries":2}
    def test_31_unexecuted_claim(self):self.assertEqual(compare_receipt({"rerun_in_clean_env":True,"PASS":True})["status"],"REPRODUCIBILITY_PENDING")
    def test_32_actual_observation_matches(self):self.assertTrue(compare_receipt(self.claim,self.obs)["verified"])
    def test_33_count_mismatch(self):self.assertEqual(compare_receipt(dict(self.claim,matched_count=99),self.obs)["status"],"VERIFIED_COUNT_MISMATCH")
    def test_34_output_disagreement(self):self.assertEqual(compare_receipt(dict(self.claim,results={"x":False,"y":True}),self.obs)["status"],"RERUN_MISMATCH")
    def test_35_empty_results(self):
        s=dict(self.obs,results={},test_ids=[]);self.assertEqual(compare_receipt(s,s)["status"],"INVALID_OBSERVATION")
    def test_36_failed_test_not_pass(self):
        s=dict(self.obs,results={"x":False,"y":True});self.assertFalse(compare_receipt(dict(s,matched_count=1,total_entries=2),s)["verified"])
    def test_37_clean_claim_unattested(self):self.assertFalse(compare_receipt(self.claim,self.obs)["clean_environment_attested"])

class AccountabilityTests(unittest.TestCase):
    def setUp(self):
        self.s={"scope":"SYNTHETIC_ONLY","causality_status":"UNRESOLVED","access_status":"NONRESPONSE"}
        self.duty={"duty_scope_checked","violation_independently_checked","independent_review_completed"}
        self.remedy=self.duty|{"lawful_remedy_record_checked","implementation_evidence_checked","scope_met_checked","victim_access_and_response_opportunity","counterevidence_preserved"}
    def test_38_bm06_unresolved_bmr_missing(self):
        r=research_state(self.s);self.assertTrue(r["evidence_review_open"]);self.assertFalse(r["automatic_immunity"])
    def test_39_bm11_refuted_duty_verified(self):
        r=research_state(dict(self.s,causality_status="REFUTED_IN_FIXTURE"),self.duty|{"causality_evidence_checked"});self.assertEqual(r["gap_status"],"ACCOUNTABILITY_GAP_OPEN");self.assertEqual(r["causality_status"],"REFUTED_IN_FIXTURE")
    def test_40_refuted_no_duty_proof(self):
        r=research_state(dict(self.s,causality_status="REFUTED_IN_FIXTURE"),{"causality_evidence_checked"});self.assertEqual(r["gap_status"],"VERIFICATION_OPEN")
    def test_41_paper_closure(self):
        r=research_state(dict(self.s,remedy_verified=True),self.duty|{"lawful_remedy_record_checked"});self.assertFalse(r["remedy_track_complete"])
    def test_42_partial_remedy_keeps_evidence_open(self):
        r=research_state(self.s,self.remedy);self.assertTrue(r["remedy_track_complete"]);self.assertTrue(r["evidence_review_open"]);self.assertFalse(r["all_tracks_closed"])
    def test_43_no_causality_based_completion(self):
        r=research_state(dict(self.s,causality_status="ESTABLISHED_IN_FIXTURE"),{"causality_evidence_checked"});self.assertFalse(r["remedy_track_complete"])
    def test_44_bm12_amount_unverified(self):
        r=research_state(dict(self.s,amount_minor_units=40),{"obstruction_link_independently_checked"});self.assertIsNone(r["recoverable_amount_minor_units"]);self.assertEqual(r["recovery_route"],"EVIDENCE_REVIEW")
    def test_45_verified_absence_self_declaration(self):
        r=research_state(dict(self.s,access_status="VERIFIED_ABSENT"));self.assertEqual(r["access_status"],"REPORTED_ABSENT")
    def test_46_refusal_not_proof(self):
        r=research_state(dict(self.s,commitment_refused=True));self.assertTrue(r["access_obstruction_review_requested"]);self.assertFalse(r["actual_obstruction_established"])
    def test_47_authority_label_swap(self):
        a=research_state(dict(self.s,actor="institution"),self.duty);b=research_state(dict(self.s,actor="citizen"),self.duty);self.assertEqual(a,b)
    def test_48_ai_agreement_no_factual_promotion(self):
        self.assertEqual(research_state(self.s),research_state(dict(self.s,consensus=3,violation_verified=True)))
    def test_49_disagreement_preserved(self):self.assertFalse(compare_nodes({"x":1},{"x":1})["fact_established_by_agreement"]);self.assertTrue(compare_nodes({"x":1},{"x":2})["independent_result_disagreement"])
    def test_50_real_case_rejected(self):self.assertRaises(ValueError,research_state,{"scope":"REAL_CASE"})
    def test_51_no_score_no_enforcement(self):
        r=research_state(self.s,self.remedy);self.assertIsNone(r["total_score"]);self.assertFalse(r["automatic_guilt"]);self.assertFalse(r["enforcement_executed"])
    def test_52_consent_scope_mismatch(self):
        s={"scope":"SYNTHETIC_ONLY","private_raw_disclosed":False,"consented_purposes":["audit"],"requested_purpose":"marketing","consent_revoked":False}
        self.assertFalse(consent_review(s,{"consent_source_checked","scope_checked","redacted_view_checked","revocation_status_checked"})["reuse_allowed_in_fixture"])
    def test_53_synthetic_consent_positive_control(self):
        s={"scope":"SYNTHETIC_ONLY","private_raw_disclosed":False,"consented_purposes":["audit"],"requested_purpose":"audit","consent_revoked":False}
        self.assertTrue(consent_review(s,{"consent_source_checked","scope_checked","redacted_view_checked","revocation_status_checked"})["reuse_allowed_in_fixture"])
    def test_54_privacy_guard(self):
        self.assertEqual(consent_review({"scope":"SYNTHETIC_ONLY","private_raw_disclosed":True})["status"],"PRIVATE_DISCLOSURE_BLOCKED")

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.t="2026-12-01T00:00:00+00:00";self.now="2026-12-29T00:00:00+00:00"
        self.a=append_receipt([],"synthetic-1",self.t,self.t,{"state":"OPEN"})
        self.b=append_receipt(self.a,"synthetic-1",self.t,self.now,{"state":"TRANSFERRED"})
    def test_55_append_preserves_checkpoint(self):self.assertTrue(verify_chain(self.b,1,self.a[0]["hash"]))
    def test_56_gap_reset(self):self.assertRaises(ValueError,append_receipt,self.a,"synthetic-2",self.now,self.now,{"state":"OPEN"})
    def test_57_tamper(self):
        c=copy.deepcopy(self.b);c[0]["event"]["state"]="CLOSED";self.assertFalse(verify_chain(c,1,self.a[0]["hash"]))
    def test_58_rewrite_chain(self):
        c=append_receipt([],"synthetic-2",self.now,self.now,{"state":"OPEN"});self.assertFalse(verify_chain(c,1,self.a[0]["hash"]))
    def test_59_gap_followup_not_enforcement(self):
        r=gap_followup(self.b,1,self.a[0]["hash"],self.now,14);self.assertEqual(r["status"],"INDEPENDENT_REVIEW_REQUEST_SUGGESTED");self.assertFalse(r["automatic_action"])
    def test_60_clock_rollback(self):
        self.assertRaises(ValueError,append_receipt,self.b,"synthetic-1",self.t,self.t,{"state":"OPEN"})
if __name__=="__main__":unittest.main()
