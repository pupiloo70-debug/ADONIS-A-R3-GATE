import test from 'node:test';
import assert from 'node:assert/strict';
import {createLitigationSupport} from './litigation-support.mjs';
import {record,citation} from './fixture.mjs';
const claimed={id:'I-SYNTH',question:'Synthetic material A access?',controller:'SYNTH-ORG',access:'AVAILABLE',fact_status:'VERIFIED',correction:'VERIFIED',independent_review:true};
const open={id:'I-OTHER',question:'Synthetic material B access?',controller:'SYNTH-ORG-B',access:'NOT_PROVIDED',fact_status:'UNKNOWN',correction:'REPORTED'};
const project=(issues,extra={})=>({synthetic:true,role:'ADVOCACY',outcome:'PENDING',issues,citations:[citation],counterevidence:['Synthetic contrary account'],...extra});
const run=(p,opts={})=>createLitigationSupport([record],{partitionInvalidIssues:true,partitionOutOfScope:true,requireCorrectionEvidence:true,...opts})(JSON.stringify(p));
const pending=(r)=>{assert.equal(r.verification_status,'OPEN');assert.equal(r.next_action,'REVIEW_SOURCE_ACCESS_AND_INDEPENDENCE');assert.equal(r.independent_review,null);assert.deepEqual(r.correction_review,{status:'AUTHENTICATION_PENDING',claimed_criteria_met:true,independent_review_claimed:true,independent_authentication:false});assert.equal(r.adverse_inference,'NOT_ADJUDICATED');};
for(const [name,extra] of [
 ['bare self-reported flags',{}],
 ['grant alone',{remediation_events:[{type:'REVIEW_GRANTED',source_ref:'SYNTH-GRANT'}]}],
 ['same-controller self-review',{reviewer_id:'SYNTH-ORG',source_ref:'SYNTH-SELF'}],
 ['partial access assertion',{remediation_events:[{type:'ACCESS_PARTIAL',material_id:'SYNTH-A'}]}],
 ['later revoked access',{remediation_events:[{type:'ACCESS_PERFORMED'},{type:'ACCESS_REVOKED'}]}],
 ['untrusted proof-shaped field',{correction_evidence:{authenticated:true,reviewer_id:'SYNTH-OTHER',source_ref:'SYNTH-UNVERIFIED'}}],
 ['wrong material receipt',{material_id:'SYNTH-A',correction_evidence:{material_id:'SYNTH-B',authenticated:true}}]
])test(name,()=>pending(run(project([{...claimed,...extra}])).rows[0]));
test('won outcome not independent authentication',()=>pending(run(project([claimed],{outcome:'WON'})).rows[0]));
test('preserve unrelated verification, counterevidence and authority boundary',()=>{const r=run(project([claimed,open],{requested_rule_change:true}));pending(r.rows[0]);assert.equal(r.rows[1].verification_status,'OPEN');assert.equal(r.rows[1].next_action,'PREPARE_CONTROLLER_EXPLANATION_REQUEST');assert.equal(r.rows[1].controller,open.controller);assert.deepEqual(r.counterevidence,['Synthetic contrary account']);assert.equal(r.scope_review.status,'PARTIAL_SCOPE_HOLD');assert.equal(r.scope_review.authority_changed,false);assert.equal(r.legal_liability,'NOT_ADJUDICATED');assert.equal(r.total_score,null);assert.equal(r.filing_authorized,false);});
test('ordinary missing source stays open',()=>{const r=run(project([open])).rows[0];assert.equal(r.verification_status,'OPEN');assert.equal(r.next_action,'PREPARE_CONTROLLER_EXPLANATION_REQUEST');assert.equal(r.correction_review.status,'OPEN');assert.equal(r.correction_review.independent_authentication,false);});
test('legacy synthetic match stays unchanged',()=>{const r=run(project([claimed]),{requireCorrectionEvidence:false}).rows[0];assert.equal(r.verification_status,'SYNTHETIC_CRITERIA_MET');assert.equal(r.next_action,'RETAIN_REVIEW_RECORD');assert.equal(r.independent_review,true);assert.equal(Object.hasOwn(r,'correction_review'),false);});
test('real input still rejected',()=>assert.throws(()=>run(project([claimed],{synthetic:false})),/INVALID_SYNTHETIC_PROJECT/));
