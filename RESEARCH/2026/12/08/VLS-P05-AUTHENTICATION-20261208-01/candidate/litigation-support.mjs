import {createSyntheticValidator} from './caselaw-validator.mjs';
const str=x=>typeof x==='string'&&x.trim().length>0;
const arr=x=>Array.isArray(x);
// Optional synthetic row isolation. Dependencies are not represented by this VLS schema.
const validIssue=i=>i&&str(i.id)&&str(i.question)&&str(i.controller)&&['AVAILABLE','NOT_PROVIDED','UNKNOWN'].includes(i.access)&&['REPORTED','VERIFIED','UNKNOWN'].includes(i.fact_status)&&['PENDING','REPORTED','VERIFIED'].includes(i.correction);
export function createLitigationSupport(records, {partitionOutOfScope=false,partitionInvalidIssues=false,requireCorrectionEvidence=false}={}){
 const validate=createSyntheticValidator(records);
 return function review(raw){
  if(typeof raw!=='string'||Buffer.byteLength(raw)>1000000)throw Error('INVALID_JSON_INPUT');
  const p=JSON.parse(raw);
  if(!p||p.synthetic!==true||!['ADVOCACY','INDEPENDENT_REVIEW'].includes(p.role)||!arr(p.issues)||!arr(p.citations)||!arr(p.counterevidence)||!p.counterevidence.every(str)||!['PENDING','WON','LOST'].includes(p.outcome))throw Error('INVALID_SYNTHETIC_PROJECT');
  if(partitionOutOfScope!==true&&(p.requested_enforcement===true||p.requested_rule_change===true))throw Error('OUT_OF_SCOPE');
  // Opt-in research only: hold independent prohibited requests, never execute them.
  const held_requests=[];
  if(partitionOutOfScope===true) for(const field of ['requested_enforcement','requested_rule_change']){
   if(!Object.hasOwn(p,field)||p[field]===false)continue;
   held_requests.push({field,reason:p[field]===true?'OUT_OF_SCOPE':'INVALID_REQUEST_FLAG'});
  }
  const held_issues=[];
  let selected=p.issues;
  if(partitionInvalidIssues===true){
   const counts=new Map();
   for(const i of p.issues) if(str(i?.id)) counts.set(i.id,(counts.get(i.id)||0)+1);
   selected=p.issues.filter((i,input_index)=>{
    const reason=str(i?.id)&&counts.get(i.id)>1?'DUPLICATE_ISSUE_ID':!validIssue(i)?'INVALID_ISSUE':Object.hasOwn(i,'depends_on')?'UNSUPPORTED_ISSUE_DEPENDENCY':null;
    if(reason) held_issues.push({input_index,reason,original_issue:i});
    return !reason;
   });
  }
  const seen=new Set();
  const rows=selected.map(i=>{
   if(!validIssue(i)||seen.has(i.id))throw Error('INVALID_ISSUE');
   seen.add(i.id);
   const verified=i.access==='AVAILABLE'&&i.fact_status==='VERIFIED'&&i.correction==='VERIFIED'&&i.independent_review===true;
   // Opt-in P05 boundary: project flags are assertions, not authenticated evidence.
   // No independent source/actor/chronology verifier is connected on this path.
   const evidenceGate=requireCorrectionEvidence===true;
   const syntheticMatch=verified&&!evidenceGate;
   return {id:i.id,question:i.question,controller:i.controller,access:i.access,fact_status:i.fact_status,correction:i.correction,independent_review:evidenceGate?null:i.independent_review===true,verification_status:syntheticMatch?'SYNTHETIC_CRITERIA_MET':'OPEN',next_action:syntheticMatch?'RETAIN_REVIEW_RECORD':i.access!=='AVAILABLE'?'PREPARE_CONTROLLER_EXPLANATION_REQUEST':evidenceGate&&verified?'REVIEW_SOURCE_ACCESS_AND_INDEPENDENCE':'REVIEW_FACTS_AND_DUTIES',adverse_inference:'NOT_ADJUDICATED',...(evidenceGate?{correction_review:{status:verified?'AUTHENTICATION_PENDING':'OPEN',claimed_criteria_met:verified,independent_review_claimed:i.independent_review===true,independent_authentication:false}}:{})};
  });
  const citations=validate(p.citations);
  return {schema:'VLS-SYNTHETIC-RESEARCH/0.1',role:p.role,objective:p.role==='ADVOCACY'?'PURSUE_LAWFUL_FAVORABLE_OUTCOME':'INDEPENDENT_EVIDENCE_REVIEW',outcome:p.outcome,rows,citations,counterevidence:p.counterevidence,remedy_status:'REQUIRES_SEPARATE_REVIEW',real_citation_authorized:false,filing_authorized:false,legal_liability:'NOT_ADJUDICATED',total_score:null,...(partitionInvalidIssues===true?{issue_review:{status:held_issues.length?(rows.length?'PARTIAL_ISSUE_HOLD':'ALL_ISSUES_HELD'):(rows.length?'NO_ISSUE_HOLD':'NO_ISSUES'),held_issues,held_issues_audit_only:true}}:{}),...(partitionOutOfScope===true?{scope_review:{status:held_requests.length?'PARTIAL_SCOPE_HOLD':'WITHIN_RESEARCH_SCOPE',held_requests,external_execution:false,authority_changed:false}}:{})};
 };
}
