import test from 'node:test';
import assert from 'node:assert/strict';
import {createLitigationSupport} from './litigation-support.mjs';
import {createSyntheticValidator} from './caselaw-validator.mjs';
import {record,citation} from './fixture.mjs';
const fixture=()=>({synthetic:true,role:'ADVOCACY',outcome:'LOST',issues:[{id:'Q1',question:'Synthetic source access?',controller:'ORG-SYN',access:'NOT_PROVIDED',fact_status:'UNKNOWN',correction:'REPORTED'}],citations:[citation],counterevidence:['Synthetic alternative account'],requested_rule_change:true});
for (const [label,registry] of [['null',null],['object',{records:[record]}],['string','bad'],['undefined',undefined]]) test('invalid registry '+label+' isolates citation and retains duty inquiry',()=>{
 const p=fixture();const o=createLitigationSupport(registry,{partitionOutOfScope:true})(JSON.stringify(p));
 assert.equal(o.citations.registry_status,'INVALID_REGISTRY_ENVELOPE');assert.equal(o.citations.results[0].status,'BLOCKED');assert.equal(o.rows[0].next_action,'PREPARE_CONTROLLER_EXPLANATION_REQUEST');assert.equal(o.rows[0].verification_status,'OPEN');assert.deepEqual(o.counterevidence,p.counterevidence);assert.equal(o.scope_review.status,'PARTIAL_SCOPE_HOLD');assert.equal(o.total_score,null);assert.equal(o.filing_authorized,false);assert.equal(o.legal_liability,'NOT_ADJUDICATED');
});
for(const k of ['court','date','jurisdiction','procedure','issue']) test('blank '+k+' cannot pass merely by matching',()=>{
 const r={...record,id:'SYNTH-BAD',[k]:' '};const c={...citation,id:r.id,[k]:' '};const out=createSyntheticValidator([r,record])([c,citation]);assert.deepEqual(out.results.map(x=>x.status),['BLOCKED','SYNTHETIC_MATCH_ONLY']);
});
test('valid empty registry is not malformed envelope',()=>{const out=createSyntheticValidator([])([citation]);assert.equal(out.results[0].status,'BLOCKED');assert.equal(out.registry_status,undefined)});
test('valid registry and mixed request remain distinct',()=>{const out=createLitigationSupport([record],{partitionOutOfScope:true})(JSON.stringify(fixture()));assert.equal(out.citations.results[0].status,'SYNTHETIC_MATCH_ONLY');assert.equal(out.scope_review.status,'PARTIAL_SCOPE_HOLD');assert.equal(out.rows[0].verification_status,'OPEN')});
