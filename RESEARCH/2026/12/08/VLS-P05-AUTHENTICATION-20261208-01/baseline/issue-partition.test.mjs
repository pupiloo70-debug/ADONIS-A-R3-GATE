import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createLitigationSupport} from './litigation-support.mjs';
import {record,citation} from './fixture.mjs';
const cases=JSON.parse(readFileSync(new URL('./issue-fixtures.json',import.meta.url),'utf8'));
const review=(issues,opts={partitionInvalidIssues:true,partitionOutOfScope:true},edit={})=>createLitigationSupport([record],opts)(JSON.stringify({synthetic:true,role:'ADVOCACY',outcome:'LOST',issues,citations:[citation,{...citation,id:'SYNTH-UNREGISTERED'}],counterevidence:['Synthetic alternative account'],...edit}));
for(const c of cases){test(c.name,()=>{
 const x=review(c.issues,undefined,c.edit||{});
 assert.deepEqual(x.rows.map(r=>r.id),c.accepted);
 assert.equal(x.issue_review.status,c.status);
 assert.deepEqual(x.issue_review.held_issues.map(r=>[r.input_index,r.reason]),c.held);
 for(const row of x.issue_review.held_issues) assert.deepEqual(row.original_issue,c.issues[row.input_index]);
 for(const row of x.rows){assert.equal(row.next_action,'PREPARE_CONTROLLER_EXPLANATION_REQUEST');assert.equal(row.verification_status,'OPEN');assert.equal(row.adverse_inference,'NOT_ADJUDICATED');}
 assert.deepEqual(x.counterevidence,['Synthetic alternative account']);
 assert.deepEqual(x.citations.results.map(r=>r.status),['SYNTHETIC_MATCH_ONLY','BLOCKED']);
 assert.equal(x.scope_review.status,c.edit?.requested_rule_change?'PARTIAL_SCOPE_HOLD':'WITHIN_RESEARCH_SCOPE');
 assert.equal(x.scope_review.external_execution,false);assert.equal(x.scope_review.authority_changed,false);
 assert.equal(x.remedy_status,'REQUIRES_SEPARATE_REVIEW');assert.equal(x.total_score,null);assert.equal(x.real_citation_authorized,false);assert.equal(x.filing_authorized,false);assert.equal(x.legal_liability,'NOT_ADJUDICATED');
});}
test('legacy API still rejects malformed mixed issue',()=>assert.throws(()=>review(cases[0].issues,{}),/INVALID_ISSUE/));
test('existing scope-only opt-in still rejects malformed issue',()=>assert.throws(()=>review(cases[0].issues,{partitionOutOfScope:true}),/INVALID_ISSUE/));
test('new issue opt-in still rejects non-synthetic project',()=>assert.throws(()=>review(cases[0].issues,undefined,{synthetic:false}),/INVALID_SYNTHETIC_PROJECT/));
