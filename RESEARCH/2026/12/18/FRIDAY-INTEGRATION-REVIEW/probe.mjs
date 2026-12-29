import {readFileSync} from 'node:fs';
import * as root from './source/root/controller-accountability-gate.mjs';
import * as p05 from './source/baseline/controller-accountability-gate.mjs';
import * as cag from './source/candidate/controller-accountability-gate.mjs';
import * as ld from './source/ld/controller-accountability-gate.mjs';
import {CentralCore} from './previous/recovered/original/src/agents.mjs';
import {createLitigationSupport} from './source/vls/litigation-support.mjs';
import {record,citation} from './source/vls/fixture.mjs';
const row=(id,over={})=>({id,case_id:'SYN-CASE',controller_id:'SYN-CONTROLLER-'+id,requested_material:'SYN-MATERIAL-'+id,request_state:'REFUSED',duty_status:'ASSERTED',evidence_status:'DOCUMENT_LINKED',source_refs:['SYN-REF-'+id],obstruction_type:'ACCESS_RESTRICTION',explanation:null,independent_access:'NO',legitimate_limitations:'NONE_REPORTED',response_verified:'YES',...over});
const envelope=(...controller_items)=>({schema:'ADONIS-0.3-CONTEXT/SYNTHETIC-1',synthetic:true,case_id:'SYN-CASE',controller_items});
let deep='SYN';for(let i=0;i<130;i++)deep={nested:deep};
const fixtures={normal:envelope(row('A'),row('C')),row_error:envelope(row('A'),row('B',{case_id:'SYN-OTHER'}),row('C')),shared:envelope(row('A',{source_refs:['SHARED']}),row('B',{case_id:'SYN-OTHER',source_refs:['SHARED']}),row('C')),deep_row:envelope(row('A'),row('B',{explanation:deep}),row('C')),deep_envelope:{...envelope(row('A')),extra:deep}};
const provided=envelope(row('A',{request_state:'PROVIDED',evidence_status:'DOCUMENT_LINKED',obstruction_type:'NONE_REPORTED',independent_access:'YES'}));
const p=JSON.parse(readFileSync(new URL('./previous/recovered/original/examples/synthetic-project.json',import.meta.url),'utf8'));
p.supplies[0].coverage='FULL';
const question={id:'SYN-Q',question:'Synthetic source access?',controller:'SYN-C',access:'NOT_PROVIDED',fact_status:'UNKNOWN',correction:'REPORTED'};
const vls={synthetic:true,role:'ADVOCACY',outcome:'LOST',issues:[question],citations:[{...citation,id:'SYN-BLOCKED',dissent:'Synthetic blocked dissent'},citation],counterevidence:['Synthetic contrary evidence']};
const vlsCases={valid_registry:[vls,[record]],registry_unavailable:[vls,null],registry_empty:[vls,[]],one_bad_question:[{...vls,issues:[null,question]},[record]],one_bad_counter:[{...vls,counterevidence:[null,'Synthetic contrary evidence']},[record]],all_bad_counter:[{...vls,counterevidence:[null,42]},[record]]};
// Expectations frozen in this script prior to invocation. Strict input failures are
// intended baseline behavior; cross-boundary integration must preserve disjoint work
// only when global integrity gates pass. No depth relaxation, no real citation.
const expect={normal:{strict:['A','C'],isolated:['A','C']},row_error:{strict:'CAG_CROSS_CASE_ITEM',isolated:['A','C']},shared:{strict:'CAG_CROSS_CASE_ITEM',isolated:['C']},deep_row:{strict:'CAG_INVALID_ITEM',isolated:['A','C']},deep_envelope:{strict:'CAG_UNEXPECTED_TOP_LEVEL_FIELD',isolated:'CAG_UNEXPECTED_TOP_LEVEL_FIELD'}};
const records=[];
const execute=(id,input,expected,fn,check)=>{try{const output=fn();records.push({id,input,expected,output,pass:check(output,null)})}catch(e){records.push({id,input,expected,error:{name:e.name,message:e.message},pass:check(null,e)})}};
for(const [kind,mod] of [['existing',cag],['LD',ld]])for(const mode of ['strict','isolated'])for(const [name,input] of Object.entries(fixtures)){
 const target=kind==='LD'&&name.startsWith('deep')?'P02_DEPTH_LIMIT':expect[name][mode];
 execute(`${kind}/${mode}/${name}`,input,target,()=>mode==='strict'?mod.reviewControllerAccountability(input):mod.reviewControllerAccountabilityIsolated(JSON.stringify(input)),(o,e)=>typeof target==='string'?e?.message===target:!e&&JSON.stringify(o.entries.map(r=>r.id))===JSON.stringify(target)&&o.total_score===null&&o.source_authentication===false&&o.action_drafts.every(x=>x.delivery==='NOT_SENT'));
}
for(const [name,mod] of [['root',root],['P05',p05],['CAG-P02',cag]])execute('provided/'+name,provided,'not certified, source verification task',()=>mod.reviewControllerAccountability(provided),(o,e)=>!e&&o.entries[0].certification==='NOT_CERTIFIED'&&o.entries[0].human_review_tasks.includes('VERIFY_REPORTED_RESPONSE_AND_SOURCE'));
execute('core/full-reported',p,'full reported but unresolved; no CAG integration',()=>{let c=new CentralCore();c.register({id:'local',connection:'LOCAL_ADAPTER_CONFIGURED',layer:'EXECUTION',runtime_ref:'src/project.mjs',capabilities:['LOCAL_RULE_EVALUATION']});c.assign({id:'SYN-TASK',agent_id:'local',capability:'LOCAL_RULE_EVALUATION'});return c.runLocal('SYN-TASK',p)},(o,e)=>!e&&o.result.rows[0].provision_status==='FULL_REPORTED'&&o.result.rows[0].resolution==='UNRESOLVED_REQUIRES_CONTENT_REVIEW'&&o.result.total_score===null&&!Object.hasOwn(o.result,'entries'));
for(const [name,[input,registry]] of Object.entries(vlsCases))execute('VLS/'+name,{input,registry},'keep Q and valid dissent; blocked citations stay blocked; held counterevidence explicit, no authorization',()=>createLitigationSupport(registry)(JSON.stringify(input)),(o,e)=>!e&&o.rows.some(r=>r.id==='SYN-Q'&&r.verification_status==='OPEN')&&o.real_citation_authorized===false&&o.filing_authorized===false&&o.citations.results[0].status==='BLOCKED'&&o.citations.results[1].status===(Array.isArray(registry)&&registry.length?'SYNTHETIC_MATCH_ONLY':'BLOCKED')&&(name==='all_bad_counter'?o.held_counterevidence?.length===2:name==='one_bad_counter'?o.counterevidence.includes('Synthetic contrary evidence')&&o.held_counterevidence?.length===1:o.counterevidence.includes('Synthetic contrary evidence')));
console.log(JSON.stringify(records,null,2));
