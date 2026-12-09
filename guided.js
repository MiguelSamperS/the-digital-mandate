function inferGuided(base,profile,answers){
 if(!Array.isArray(answers)||answers.length!==3||answers.some((v,i)=>!Number.isInteger(v)||v<0||v>(i===0?2:1)))throw Error("Incomplete conversation");
 const primary=profile.first[answers[0]], flexible=answers[1]===0;
 const prefs=[{criterion:primary.criterion,weight:5,minimum:4,reason:primary.reason[0]}];
 if(primary.criterion!=="impact")prefs.push({criterion:"impact",weight:2,minimum:3,reason:"The exercise is about a useful civic project."});
 const lines=[{criterion:"democratic_alignment",minimum:4,reason:"Common sandbox safeguard: democratic principles."}];
 const uncertainty=[];
 if(answers[2]===0){
  if(profile.holder==="fictional-tumaco")lines.push({criterion:"community_access",minimum:4,reason:"The conversation requires access for people who cannot travel."});
  if(profile.holder==="fictional-bogota")uncertainty.push({criterion:"verification",at_or_above:5,reason:"The participant wants to be consulted before a project focused on verification."});
  if(profile.holder==="fictional-cucuta")lines.push({criterion:"transparency",minimum:3,reason:"The participant needs a way to inspect the evidence."});
 }else{uncertainty.push({criterion:primary.criterion,at_or_above:5,reason:"The participant wants to review claims of exceptionally strong results."})}
 return {...base,version:base.version+1,preferences:prefs,red_lines:lines,negotiable:flexible?[{criterion:primary.criterion,minimum:3,reason:"The participant is open to a smaller first step."}]:[],uncertainty,revoked:false};
}

function fitsGuided(m,o,assess){
 const a=assess(m,o);return !a.blocked.length&&!a.refer.length&&m.authorized_actions.includes("propose")&&(!a.concessions.length||m.authorized_actions.includes("concede_within_range"));
}

function exploreGuided(data,modules,assess,budget=10){
 const active=data.mandates.filter(m=>!m.revoked);
 const keys=Object.keys(data.options[0].scores),combos=[];
 for(let mask=1;mask<(1<<modules.length);mask++){
  const parts=modules.filter((_,i)=>mask&(1<<i));if(parts.length<2||parts.length>3)continue;
  const cost=parts.reduce((s,p)=>s+p.cost,0);
  const scores=Object.fromEntries(keys.map(k=>[k,["feasibility","democratic_alignment","impact"].includes(k)?Math.min(...parts.map(p=>p.scores[k])):Math.max(...parts.map(p=>p.scores[k]))]));
  const candidate={id:"D",label:parts.map(p=>p.label[0]).join(" + "),label_es:parts.map(p=>p.label[1]).join(" + "),scores,cost,parts:parts.map(p=>p.id)};
  const blockers=active.filter(m=>!fitsGuided(m,candidate,assess)).map(m=>m.holder);
  combos.push({candidate,blockers,overBudget:cost>budget});
 }
 const accepted=combos.filter(x=>active.length&& !x.overBudget&&!x.blockers.length).sort((a,b)=>a.candidate.cost-b.candidate.cost||a.candidate.parts.join(",").localeCompare(b.candidate.parts.join(",")));
 const originals=data.options.map(o=>({id:o.id,compatible:active.filter(m=>fitsGuided(m,o,assess)).length}));
 return {examined:combos.length,withinBudget:combos.filter(x=>!x.overBudget).length,compatible:accepted.length,candidate:accepted[0]?.candidate??null,originals,active:active.length,decision:null};
}
if(typeof module !== 'undefined') module.exports={inferGuided,fitsGuided,exploreGuided};
