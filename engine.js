function validate(value, schema, path="$"){
 const errors=[],bad=s=>errors.push(path+": "+s);
 if(Object.prototype.hasOwnProperty.call(schema,"const")&&value!==schema.const)bad("unexpected constant");
 if(schema.enum&&!schema.enum.includes(value))bad("not an allowed value");
 const type=Array.isArray(value)?"array":value===null?"null":typeof value;
 if(schema.type&&(schema.type==="integer"?!Number.isInteger(value):type!==schema.type)){bad("expected "+schema.type);return errors}
 if(schema.type==="object"){
  for(const k of schema.required||[])if(!Object.prototype.hasOwnProperty.call(value,k))errors.push(path+"/"+k+": required");
  for(const k of Object.keys(value)){if(Object.prototype.hasOwnProperty.call(schema.properties||{},k))errors.push(...validate(value[k],schema.properties[k],path+"/"+k));else if(schema.additionalProperties===false)errors.push(path+"/"+k+": unknown field")}
 }
 if(schema.type==="array"){if(value.length>(schema.maxItems??Infinity))bad("too many items");if(schema.uniqueItems&&new Set(value.map(x=>JSON.stringify(x))).size!==value.length)bad("duplicate items");value.forEach((x,i)=>errors.push(...validate(x,schema.items,path+"/"+i)))}
 if(schema.type==="string"){if(value.length<(schema.minLength??0)||value.length>(schema.maxLength??Infinity))bad("invalid length");if(schema.pattern&&!new RegExp(schema.pattern).test(value))bad("invalid format")}
 if(schema.type==="integer"&&(value<schema.minimum||value>schema.maximum))bad("outside range");
 return errors;
}

function mandateErrors(m,schema,data){
 const e=validate(m,schema);
 if(e.length)return e;
 if(m.issue_id!==data.issue_id)e.push("issue_id: wrong issue");
 const parse=s=>{const t=Date.parse(s);return Number.isFinite(t)&&new Date(t).toISOString().replace(".000Z","Z")===s?t:NaN};
 if(!Number.isFinite(parse(m.expires_at))||!Number.isFinite(parse(data.as_of))||parse(m.expires_at)<=parse(data.as_of))e.push("expires_at: invalid or expired");
 for(const field of ["preferences","red_lines","negotiable","uncertainty"]){const keys=m[field].map(x=>x.criterion);if(new Set(keys).size!==keys.length)e.push(field+": duplicate criterion")}
 for(const n of m.negotiable){const p=m.preferences.find(x=>x.criterion===n.criterion);if(!p||n.minimum>p.minimum)e.push("negotiable: outside preference range")}
 return e;
}

function assessment(m,o){
 const blocked=[],refer=[],concessions=[];
 for(const [field,rows] of [["red_lines",m.red_lines],["preferences",m.preferences],["uncertainty",m.uncertainty]]){
  rows.forEach((x,i)=>{const clause="/"+field+"/"+i, value=o.scores[x.criterion];if(!Number.isInteger(value)||value<0||value>5){refer.push({clause,reason:"Unknown score: "+x.criterion});return}
   if(field==="uncertainty"){if(value>=x.at_or_above)refer.push({clause,reason:x.reason});return}
   if(value>=x.minimum)return;
   if(field==="preferences"){const j=m.negotiable.findIndex(n=>n.criterion===x.criterion&&value>=n.minimum);
    if(j>=0){concessions.push({clause:"/negotiable/"+j,reason:m.negotiable[j].reason});return}}
   blocked.push({clause,reason:x.reason});
  })
 }
 return {blocked,refer,concessions};
}

function deliberate(data,schema){
 if(data.synthetic!==true)throw Error("Synthetic scenarios only");
 const max=Math.min(12,Math.max(1,Number.isInteger(data.max_rounds)?data.max_rounds:3)), opts=data.options;
 const invalid=[],active=[],trace=[],objections=[],seen=new Set(),revocations=[];
 const counts={};for(const m of data.mandates){if(m&&typeof m.holder==="string")counts[m.holder]=(counts[m.holder]||0)+1}
 for(const m of data.mandates){const e=mandateErrors(m,schema,data);if(m&&counts[m.holder]>1)e.push("holder: duplicate");if(e.length){invalid.push({holder:m?.holder??null,errors:e});continue}if(!m.revoked)active.push(m)}
 const initial=active.slice();let rounds=0, stop="round_limit";
 function emit(r,m,action,option,clause,reason){
  if(!m.authorized_actions.includes(action))return false;
  trace.push({id:trace.length+1,round:r,agent:m.holder,action,option,clause,mandate_version:m.version,reason});return true;
 }
 for(let r=1;r<=max;r++){
  rounds=r;let changed=false;
  for(const event of (data.revocations||[]).filter(x=>x.round===r)){const i=active.findIndex(m=>m.holder===event.holder);if(i>=0){const m=active.splice(i,1)[0];revocations.push({round:r,holder:m.holder,version:m.version+1});changed=true}}
  if(!active.length){stop="no_active_mandates";break}
  const offset=(r-1)%active.length, order=active.slice(offset).concat(active.slice(0,offset));
  for(const m of order){
   const candidates=opts.map(o=>({o,a:assessment(m,o)}));
   const admissible=candidates.filter(({a})=>!a.blocked.length&&!a.refer.length&&(!a.concessions.length||m.authorized_actions.includes("concede_within_range")));
   admissible.sort((a,b)=>{const score=x=>m.preferences.reduce((s,p)=>s+p.weight*(x.o.scores[p.criterion]??0),0);return score(b)-score(a)||(a.o.id<b.o.id?-1:a.o.id>b.o.id?1:0)});
   const next=admissible.find(({o})=>!seen.has(o.id));
   if(next&&m.authorized_actions.includes("propose")){
    next.a.concessions.forEach(x=>emit(r,m,"concede_within_range",next.o.id,x.clause,x.reason));
    emit(r,m,"propose",next.o.id,"/authorized_actions/"+m.authorized_actions.indexOf("propose"),"Highest-scoring remaining admissible option.");seen.add(next.o.id);changed=true;
   }else emit(r,m,"abstain",null,"/authorized_actions/"+m.authorized_actions.indexOf("abstain"),"No new authorized proposal.");
   for(const {o,a} of candidates){
    if(!seen.has(o.id))continue;
    for(const [action,rows] of [["object",a.blocked],["refer_back",a.refer]]){
     for(const x of rows){const k=JSON.stringify([m.holder,o.id,action,x.clause]);if(objections.some(y=>y.key===k))continue;const logged=emit(r,m,action,o.id,x.clause,x.reason);objections.push({key:k,holder:m.holder,option:o.id,action,clause:x.clause,reason:x.reason,logged});}
    }
   }
  }
  if(!changed){stop="no_new_admissible_options";break}
 }
 // Include objections even when an option was proposed after that agent's final turn.
 const rows=opts.map(o=>({option:o.id,checks:active.map(m=>({holder:m.holder,...assessment(m,o),proposal_authorized:m.authorized_actions.includes("propose"),concession_authorized:m.authorized_actions.includes("concede_within_range")}))}));
 const shared=rows.filter(row=>active.length&&seen.has(row.option)&&row.checks.every(x=>!x.blocked.length&&!x.refer.length&&x.proposal_authorized&&(!x.concessions.length||x.concession_authorized))).map(row=>row.option);
 const unresolved=rows.flatMap(row=>row.checks.flatMap(x=>[...x.blocked.map(y=>({holder:x.holder,option:row.option,action:"object",...y})),...x.refer.map(y=>({holder:x.holder,option:row.option,action:"refer_back",...y}))]));
 return {mode:"deterministic",rounds,stop,active:active.map(m=>m.holder),invalid,revocations,trace,proposed:[...seen],shared,unresolved,checks:rows,decision:null,status:shared.length?"human_review_required":"no_shared_option"};
}

function humanReview(data,result,holder,kind,option,trace_id,amendment){
 const m=data.mandates.find(x=>x.holder===holder);
 if(!m||m.revoked||result.revocations.some(x=>x.holder===holder)||!result.active.includes(holder))throw Error("No active mandate");
 if(!["ratify","reject","misrepresented","changed_mind"].includes(kind))throw Error("Unknown review");
 const event={holder,kind,option:option??null,trace_id:trace_id??null,mandate_version:m.version,decision:null};
 if(kind==="ratify"&&!result.proposed.includes(option))throw Error("Select an advisory proposal");
 if(kind==="misrepresented"&&!result.trace.some(t=>t.id===trace_id&&t.agent===holder))throw Error("Select a trace entry for this holder");
 if(kind==="changed_mind"){if(!amendment)throw Error("Explicit revised mandate required");event.new_mandate={...amendment,holder:m.holder,issue_id:m.issue_id,version:m.version+1,final_authority:"human"}}
 return event;
}
if(typeof module !== 'undefined') module.exports={validate,mandateErrors,assessment,deliberate,humanReview};
