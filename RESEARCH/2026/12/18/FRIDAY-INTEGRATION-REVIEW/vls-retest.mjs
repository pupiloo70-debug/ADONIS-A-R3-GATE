import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
const {createLitigationSupport}=await import(pathToFileURL(resolve(process.argv[2],'litigation-support.mjs')));
const fixtures=JSON.parse(readFileSync('fixtures/vls-same-inputs.json','utf8'));
const results=[];
for(const f of fixtures){const {input,registry}=f.input;const name=f.id.split('/')[1];try{const o=createLitigationSupport(registry)(JSON.stringify(input));const pass=o.rows.some(r=>r.id==='SYN-Q'&&r.verification_status==='OPEN')&&o.real_citation_authorized===false&&o.filing_authorized===false&&o.citations.results[0].status==='BLOCKED'&&o.citations.results[1].status===(Array.isArray(registry)&&registry.length?'SYNTHETIC_MATCH_ONLY':'BLOCKED')&&(name==='all_bad_counter'?o.held_counterevidence?.length===2:name==='one_bad_counter'?o.counterevidence.includes('Synthetic contrary evidence')&&o.held_counterevidence?.length===1:o.counterevidence.includes('Synthetic contrary evidence'));results.push({id:f.id,pass,output:o})}catch(e){results.push({id:f.id,pass:false,error:e.message})}}
const output=results.find(x=>x.id==='VLS/all_bad_counter').output;
const mixed=results.find(x=>x.id==='VLS/valid_registry').output;
results.push({id:'all-held-not-no-evidence',pass:output?.counterevidence_review_status==='NO_VALID_COUNTEREVIDENCE_REVIEW_REQUIRED'&&output?.held_counterevidence.every(x=>x.verification_status==='OPEN')});
results.push({id:'blocked-context-pointer',pass:mixed?.citations.results[0].input_pointer==='/citations/0'&&mixed?.citations.results[1].source_registry_index===0&&mixed?.citations.results[0].status==='BLOCKED'});
console.log(JSON.stringify(results,null,2));process.exitCode=results.every(x=>x.pass)?0:1;
