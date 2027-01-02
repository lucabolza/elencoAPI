/** Shared browser/Worker taxonomy and project planning. No provider calls. */
export function taxNormalize(s){return String(s??"").normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/[^a-z0-9]+/g," ").trim()}
export function hasTerm(text,term){const t=taxNormalize(term);return t!==""&&(" "+text+" ").includes(" "+t+" ")}
export function taxonomyTags(tax,category,name,it,en){
  const n=taxNormalize(name+" "+it+" "+en);
  return tax.topics.filter(t=>t.categories.includes(category)&&(t.all_category||t.terms.some(x=>hasTerm(n,x)))).map(t=>t.id);
}
export function projectPlan(tax,items,query,{freeOnly=true,noKey=false,limit=3}={}){
  const q=taxNormalize(query);
  const detected=tax.topics.filter(t=>t.terms.some(x=>hasTerm(q,x))).slice(0,8);
  const free=new Set(["free_access","free_tier"]),all=items.filter(r=>r.kind!=="mcp"||detected.some(t=>t.id==="mcp"));
  const score=r=>(free.has(r.pricing)?8:0)+(r.auth==="none"?3:0)+(r.state==="ok"?4:r.state==="authentication_required"?2:0)+(r.data_license&&r.data_license!=="unverified"?2:0);
  const compact=r=>({id:r.id,name:r.name,documentation:r.documentation,auth:r.auth,pricing:r.pricing,state:r.state,data_license:r.data_license??"unverified",resource_type:r.resource_type??"unmapped",description:r.description??{},pricing_note:r.pricing_note??"",pricing_source:r.pricing_source??null});
  const components=detected.map(t=>{
    const candidates=all.filter(r=>r.topics?.includes(t.id));
    const eligible=candidates.filter(r=>(!freeOnly||free.has(r.pricing))&&(!noKey||r.auth==="none")).sort((a,b)=>score(b)-score(a)||a.name.localeCompare(b.name));
    return {id:t.id,it:t.it,en:t.en,total:candidates.length,eligible:eligible.length,items:eligible.slice(0,limit).map(compact)};
  });
  return {query,free_only:freeOnly,no_key:noKey,components,notice:"Topic matches are suggestions, not guaranteed compatibility. Free tiers have quotas and may charge overages; free access does not confer commercial or redistribution rights. Review quotas and terms at the provider links."};
}

// Rank related resources by shared topics first, then category and evidence.
// A match is a discovery hint, never a claim of interchangeable functionality.
export function relatedCandidates(items, source, limit=6) {
  const topics=new Set(source.topics||[]), free=new Set(["free_access","free_tier"]);
  const score=r=>{
    const shared=(r.topics||[]).filter(t=>topics.has(t));
    const same=r.category_id===source.category_id;
    return {shared,same,rank:shared.length*100+(same?20:0)+(free.has(r.pricing)?5:0)+(r.auth==="none"?2:0)+(r.state==="ok"?2:0)+(r.data_license&&r.data_license!=="unverified"?1:0)};
  };
  return items.filter(r=>r.id!==source.id&&r.kind===source.kind).map(r=>({r,...score(r)}))
    .filter(x=>x.shared.length||x.same)
    .sort((a,b)=>b.rank-a.rank||a.r.name.localeCompare(b.r.name)||a.r.id.localeCompare(b.r.id))
    .slice(0,limit).map(({r,shared,same})=>({...r,match_topics:shared,match_basis:shared.length?"shared_topics":"same_category",same_category:same}));
}

// History is the ordered sequence of recorded observations, not time-weighted uptime.
export function healthEvidence(r) {
  const history=String(r.history??r.test?.history??"").slice(-30).replace(/[^ocgp]/g,"");
  const counts={ok:0,authentication_required:0,unreachable:0,limited:0};
  const states={o:"ok",c:"authentication_required",g:"unreachable",p:"limited"};
  for(const s of history)counts[states[s]]++;
  return {kind:r.test_kind??r.test?.kind??"unknown",state:r.state??r.test?.state??"unknown",
    latency_ms:r.latency_ms??r.test?.latency_ms??null,observations:history.length,history,counts,
    success_ratio:history.length?Math.round(counts.ok/history.length*1000)/10:null,
    notice:"Observation success percentage, not uptime; documentation reachability does not establish API availability."};
}
export function healthOverview(items,snapshot) {
  const kinds={},states={},coverage={total:items.length,recorded:0,documented_free:0,documented_license:0};
  for(const r of items){
    const h=healthEvidence(r), k=kinds[h.kind]??={total:0,ok:0,authentication_required:0,unreachable:0,limited:0,unknown:0};
    k.total++;k[h.state]=(k[h.state]??0)+1;states[h.state]=(states[h.state]??0)+1;
    if(h.observations)coverage.recorded++;
    if(["free_access","free_tier"].includes(r.pricing))coverage.documented_free++;
    if(r.data_license&&r.data_license!=="unverified")coverage.documented_license++;
  }
  return {snapshot,coverage,kinds,states,notice:"Date of last full catalogue check; individual observations may differ. No realtime SLA, commercial permission or cost guarantee."};
}
export function zeroCostPlan(tax,items,query,{allowTiers=false,noKey=false,requireLicense=false}={}){
  const types=new Set(allowTiers?["free_access","free_tier"]:["free_access"]);
  const eligible=items.filter(r=>types.has(r.pricing)&&(!requireLicense||(r.data_license&&r.data_license!=="unverified")));
  const plan=projectPlan(tax,eligible,query,{freeOnly:true,noKey});
  const detected=plan.components.length,covered=plan.components.filter(c=>c.items.length).length;
  return {...plan,allow_tiers:allowTiers,require_documented_data_license:requireLicense,
    coverage:{detected,covered,missing:plan.components.filter(c=>!c.items.length).map(c=>c.id)},
    components:plan.components.map(c=>({...c,eligible:c.eligible,total:items.filter(r=>r.topics?.includes(c.id)).length,
      items:c.items.map(r=>({...r,review_required:["provider_terms","usage_limits",...(r.data_license==="unverified"?["data_license"]:[]),...(r.pricing==="free_tier"?["overages"]:[])]}))})),
    notice:"No paid access class selected. Actual zero cost is not guaranteed: verify provider quotas, eligibility, overages and commercial/redistribution terms. Documented data licence is not a commercial-use guarantee."};
}
