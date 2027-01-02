import {healthEvidence,healthOverview,zeroCostPlan,relatedCandidates,taxNormalize} from "./taxonomy.mjs";
import creaMotore from "./motore.mjs";
const it=document.documentElement.lang==="it", t=(a,b)=>it?a:b;
const $=id=>document.getElementById(id), el=(tag,txt,cls)=>{const x=document.createElement(tag);if(txt!==undefined)x.textContent=txt;if(cls)x.className=cls;return x};
const add=(parent,...children)=>(parent.append(...children),parent);
const button=(txt,fn,primary=false)=>{const x=el("button",txt,primary?"studio-primary":"");x.type="button";x.onclick=fn;return x};
const link=(txt,url)=>{const x=el("a",txt);try{const u=new URL(url,location.href);if(["https:","http:"].includes(u.protocol)){x.href=u.href;x.rel="noopener noreferrer";x.target="_blank"}}catch{}return x};
const label=(txt,control)=>add(el("label"),el("span",txt),control);
const check=(txt,id)=>{const x=el("input");x.type="checkbox";x.id=id;return add(el("label",undefined,"studio-filter"),x,el("span",txt))};
const select=(id,options)=>{const x=el("select");x.id=id;for(const [v,n] of options){const o=el("option",n);o.value=v;x.append(o)}return x};
const input=(id,placeholder)=>{const x=el("input");x.id=id;x.type="search";x.maxLength=200;x.placeholder=placeholder;return x};
const status=txt=>$("studio-status").textContent=txt, result=$("studio-result"),panel=$("studio-panel");
const PR={free_access:t("Accesso gratuito documentato","Documented free access"),free_tier:t("Quota gratuita","Free tier"),development_only:t("Solo sviluppo","Development only"),noncommercial:t("Non commerciale","Noncommercial"),unknown:t("Costo non verificato","Unverified pricing")};
const STATE={ok:t("Risposta positiva","Successful response"),authentication_required:t("Autenticazione richiesta","Authentication required"),unreachable:t("Non raggiungibile nel controllo","Unreachable in check"),limited:t("Accesso limitato","Limited access"),unknown:t("Non verificato","Unknown")};
const KIND={documentation:t("Documentazione","Documentation"),example:t("Esempio API","API example"),endpoint:t("Endpoint","Endpoint"),mcp_handshake:t("Handshake MCP","MCP handshake")};
const unknown=t("Non verificato","Unverified"), codeURL="https://ronzapi.lukabolza.workers.dev";
let index,engine,loaded,mode="search",page=0,lastRows=[],lastQuery="",selected=new Map(),sequence=0;
function load(){
  if(!loaded)loaded=fetch(new URL("../api/v1/index.json",import.meta.url)).then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(data=>{
    index=data;const c=data.search_config;engine=creaMotore(data.items.map(r=>[r.category_id,r.name,r.documentation,r.description.it,r.auth,null,0,null,r.description.en,null]),c.categories,c.synonyms);return data
  }).catch(e=>{loaded=null;throw e});
  return loaded;
}
function history(r){
 const h=healthEvidence(r),box=el("div");box.append(el("p",(KIND[h.kind]||h.kind)+" · "+(STATE[h.state]||unknown)),el("p",h.latency_ms===null?unknown:h.latency_ms+" ms · "+t("ultima risposta registrata","last recorded response")));
 if(h.observations){const strip=el("div",undefined,"studio-history");strip.setAttribute("aria-label",t("Cronologia dei controlli","Check history"));for(const s of h.history){const q=el("span");q.dataset.state=s;q.title=STATE[({o:"ok",c:"authentication_required",g:"unreachable",p:"limited"})[s]];strip.append(q)}box.append(strip,el("p",h.counts.ok+"/"+h.observations+" "+t("risposte positive (non uptime)","positive checks (not uptime)")))}
 else box.append(el("p",t("Nessuna osservazione storica","No recorded observations")));
 return box;
}
function download(data,name){const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"})),a=el("a");a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function publicRow(r){const {_n,_d,_c,...rest}=r;return rest}
function card(r,{related=false,health=false}={}){
 const x=el("article",undefined,"studio-card"),name=el("h3",r.name);
 add(x,name,el("p",r.description?.[it?"it":"en"]||""),el("p",(PR[r.pricing]||unknown)+" · "+r.auth),el("p",t("Licenza dati: ","Data licence: ")+(r.data_license==="unverified"?unknown:r.data_license||unknown)),link(t("Documentazione ufficiale","Official documentation"),r.documentation));
 if(r.pricing_source)x.append(el("p",r.pricing_note||""),link(t("Fonte del prezzo","Pricing source"),r.pricing_source));
 if(health)x.append(history(r));
 else {const d=el("details");add(d,el("summary",t("Controlli registrati","Recorded checks")),history(r));x.append(d)}
 const cmp=button(selected.has(r.id)?t("Rimuovi dal confronto","Remove from comparison"):t("Aggiungi al confronto","Add to comparison"),()=>{if(selected.has(r.id)){selected.delete(r.id);cmp.textContent=t("Aggiungi al confronto","Add to comparison")}else if(selected.size<4){selected.set(r.id,r);cmp.textContent=t("Rimuovi dal confronto","Remove from comparison")}else{status(t("Massimo 4 risorse","Maximum 4 resources"));return}updateTabs()});
 x.append(cmp);
 if(related){const rel=el("details");add(rel,el("summary",t("Alternative correlate","Related alternatives")));rel.addEventListener("toggle",()=>{if(rel.open&&rel.childElementCount===1)for(const v of relatedCandidates(index.items,r,4))rel.append(add(el("p"),link(v.name,v.documentation),el("small"," · "+(PR[v.pricing]||unknown))))});x.append(rel)}
 return x;
}
const tabs=[["search",t("Ricerca API / MCP","Find API / MCP")],["zero",t("Progetto zero costi","Zero-cost project")],["compare",t("Confronto","Compare")],["health",t("Affidabilità","Health")]];
function updateTabs(){const nav=$("studio-tabs");nav.replaceChildren();for(const [id,title] of tabs){const b=button(title+(id==="compare"&&selected.size?" ("+selected.size+")":""),()=>open(id));b.setAttribute("aria-pressed",String(mode===id));b.dataset.mode=id;nav.append(b)}}
async function run(fn){const seq=++sequence;status(t("Caricamento…","Loading…"));try{await load();if(seq===sequence){status("");fn()}}catch{if(seq===sequence)status(t("Catalogo non disponibile. Riprova.","Catalogue unavailable. Try again."))}}
function renderRows(){result.replaceChildren(el("p",lastRows.length+" "+t("risorse corrispondenti","matching resources")));const list=el("div",undefined,"studio-grid");for(const r of lastRows.slice(page*24,page*24+24))list.append(card(r,{related:true,health:mode==="health"}));result.append(list);
 const actions=el("div",undefined,"studio-controls");if(page)actions.append(button(t("Precedenti","Previous"),()=>{page--;renderRows()}));if((page+1)*24<lastRows.length)actions.append(button(t("Successive","Next"),()=>{page++;renderRows()}));if(lastRows.length)actions.append(button(t("Esporta risultati (max 500)","Export results (max 500)"),()=>download(lastRows.slice(0,500).map(publicRow),"ronzapi-results.json")));result.append(actions)}
function searchRows(q,kind,price,auth,sort,lic,onlySuccess){
 const found=q?engine.cerca(q):null;
 if(found&&found.ignorate.length&&!found.esiti.size&&!found.vuota)return [];
 const keys=found&&!found.vuota?[...found.esiti.keys()]:index.items.map((_,i)=>i);
 return keys.map(i=>({r:index.items[i],score:(found?.esiti.get(i)||0)-(found?.parziali.has(i)?10000:0)})).filter(({r})=>(!kind||r.kind===kind)&&(!price||r.pricing===price)&&(!auth||r.auth===auth)&&(!lic||r.data_license!=="unverified")&&(!onlySuccess||r.test_kind!=="documentation"&&r.state==="ok")&&(!found?.intenti.includes("nokey")||r.auth==="none")&&(!found?.intenti.includes("ok")||r.state==="ok"&&r.test_kind==="example")&&(!found?.intenti.includes("cors")||r.cors==="reported_yes")&&(!found?.intenti.includes("su")||["ok","authentication_required"].includes(r.state))).sort((a,b)=>sort==="latency"?(a.r.latency_ms??Infinity)-(b.r.latency_ms??Infinity)||b.score-a.score:sort==="name"?a.r.name.localeCompare(b.r.name):b.score-a.score||a.r.name.localeCompare(b.r.name)).map(x=>x.r);
}
function searchPanel(){
 const f=el("form"); const q=input("studio-query",t("Es. calcio senza chiave, treni, ricette","E.g. keyless football, trains, recipes"));
 const controls=el("div",undefined,"studio-controls");
 add(controls,label(t("Tipo","Type"),select("studio-kind",[["",t("Tutti","All")],["api","API"],["mcp","MCP"]])),label(t("Prezzo","Pricing"),select("studio-price",[["",t("Tutti","All")],...Object.entries(PR)])),label(t("Autenticazione","Authentication"),select("studio-auth",[["",t("Tutte","All")],["none",t("Senza chiave","No key")],["api_key","API key"],["oauth","OAuth"]])),label(t("Ordine","Sort"),select("studio-sort",[["relevance",t("Pertinenza","Relevance")],["name",t("Nome","Name")],["latency",t("Ultima latenza registrata","Last recorded latency")]])));
 const submit=el("button",t("Cerca","Search"),"studio-primary");submit.type="submit";
 add(f,label(t("Cerca risorsa o esigenza","Search resources or needs"),q),controls,check(t("Solo licenza dati documentata","Documented data licence only"),"studio-license"),check(t("Solo endpoint/esempio/handshake con risposta positiva","Successful endpoint/example/handshake only"),"studio-ok"),submit);
 f.onsubmit=e=>{e.preventDefault();run(()=>{lastRows=searchRows(q.value,$("studio-kind").value,$("studio-price").value,$("studio-auth").value,$("studio-sort").value,$("studio-license").checked,$("studio-ok").checked);page=0;renderRows()})};
 panel.append(f,add(el("p"),link(t("MCP: endpoint (POST)","MCP endpoint (POST)"),codeURL+"/mcp"),el("span"," · "),link("OpenAPI",codeURL+"/api/v1/dynamic-openapi.json")),button(t("Copia indirizzo MCP Ronzapi","Copy Ronzapi MCP URL"),async()=>{try{await navigator.clipboard.writeText(codeURL+"/mcp");status(t("Indirizzo copiato","URL copied"))}catch{status(codeURL+"/mcp")}}));
}
function zeroPanel(){
 const f=el("form"),q=el("textarea",undefined,"studio-textarea");q.rows=3;q.required=true;q.maxLength=200;q.id="studio-project";q.placeholder=t("Un'app viaggi con voli, treni, hotel e meteo","A travel app with flights, trains, hotels and weather");
 const sub=el("button",t("Trova piano","Find plan"),"studio-primary");sub.type="submit";
 add(f,label(t("Descrivi il tuo progetto","Describe your project"),q),check(t("Includi piani gratuiti limitati (possibili costi oltre quota)","Include limited free tiers (possible overages)"),"studio-tiers"),check(t("Solo senza chiave","No key only"),"studio-nokey"),check(t("Solo licenza dati documentata (non implica uso commerciale)","Documented data licence only (not commercial permission)"),"studio-zlicense"),sub);
 f.onsubmit=e=>{e.preventDefault();run(()=>{const p=zeroCostPlan(index.search_config.taxonomy,index.items,q.value,{allowTiers:$("studio-tiers").checked,noKey:$("studio-nokey").checked,requireLicense:$("studio-zlicense").checked});result.replaceChildren(el("h2",p.coverage.covered+"/"+p.coverage.detected+" "+t("argomenti con candidati","topics with candidates")),el("p",t("Non è una garanzia di costo zero. Verifica quote, condizioni commerciali e diritti. Nessuna chiamata a fornitori.","Not a zero-cost guarantee. Check quotas, commercial terms and rights. No provider calls.")));
 for(const c of p.components){const part=el("section");part.append(el("h3",c[it?"it":"en"]+" · "+c.eligible+"/"+c.total));const grid=el("div",undefined,"studio-grid");for(const v of c.items){const r=index.items.find(x=>x.id===v.id);if(r)grid.append(card(r))}part.append(c.items.length?grid:el("p",t("Nessun candidato con questi vincoli.","No candidate under these constraints.")));result.append(part)}
 if(!p.components.length)result.append(el("p",t("Nessun argomento riconosciuto; prova termini più precisi.","No topic recognized; try more specific terms.")));
 const url=codeURL+"/api/v1/zero-cost?"+new URLSearchParams({q:q.value,allow_tiers:String(p.allow_tiers),no_key:String(p.no_key),require_documented_license:String(p.require_documented_data_license)});
 result.append(button(t("Esporta piano JSON","Export project JSON"),()=>download(p,"ronzapi-project.json")),add(el("p"),link(t("Apri endpoint REST del piano","Open REST project endpoint"),url)));
 })};panel.append(f);
}
function comparePanel(){
 panel.append(el("p",t("Aggiungi fino a quattro risorse dalla ricerca o dal progetto. Il confronto non certifica la compatibilità.","Add up to four resources from search or project. Comparison does not certify compatibility.")));
 if(!selected.size){result.append(button(t("Cerca risorse","Find resources"),()=>open("search"),true));return}
 const rows=[...selected.values()],table=el("table"),head=el("tr");head.append(el("th",t("Campo","Field")));for(const r of rows)head.append(el("th",r.name));table.append(head);
 for(const [name,get] of [[t("Prezzo","Pricing"),r=>PR[r.pricing]||unknown],[t("Autenticazione","Authentication"),r=>r.auth],[t("Licenza dati","Data licence"),r=>r.data_license==="unverified"?unknown:r.data_license],[t("Controllo","Check"),r=>(KIND[r.test_kind]||r.test_kind)+" · "+(STATE[r.state]||unknown)],[t("Latenza registrata","Recorded latency"),r=>r.latency_ms==null?unknown:r.latency_ms+" ms"],[t("Condizioni","Terms"),r=>r.pricing_note||unknown]]){const tr=el("tr");tr.append(el("th",name));for(const r of rows)tr.append(el("td",get(r)));table.append(tr)}
 result.append(add(el("div",undefined,"studio-scroll"),table));const grid=el("div",undefined,"studio-grid");for(const r of rows)grid.append(add(el("div",undefined,"studio-card"),el("strong",r.name),el("p"),link(t("Documentazione","Docs"),r.documentation),el("p"),button(t("Rimuovi","Remove"),()=>{selected.delete(r.id);open("compare")})));result.append(grid,button(t("Esporta confronto","Export comparison"),()=>download(rows.map(publicRow),"ronzapi-comparison.json")));
}
function healthPanel(){
 run(()=>{const h=healthOverview(index.items,index.snapshot),grid=el("div",undefined,"studio-grid");for(const [n,v] of [[t("Risorse catalogate","Catalogue entries"),h.coverage.total],[t("Con storico","With history"),h.coverage.recorded],[t("Gratuità documentata","Documented free"),h.coverage.documented_free],[t("Licenza documentata","Documented licence"),h.coverage.documented_license]])grid.append(add(el("div",undefined,"studio-card"),el("div",String(v),"studio-metric"),el("p",n)));panel.append(grid,el("p",t("Ultimo controllo completo: ","Last full check: ")+(h.snapshot||unknown)),el("p",t("I controlli della documentazione non provano il funzionamento dell'API. Lo storico non misura uptime o SLA.","Documentation checks do not prove API functionality. History is not uptime or SLA.")));
 const kinds=el("div",undefined,"studio-grid");for(const [k,v] of Object.entries(h.kinds))kinds.append(add(el("div",undefined,"studio-card"),el("h3",KIND[k]||k),el("p",v.ok+"/"+v.total+" "+t("risposte positive","positive checks")),el("p",Object.entries(v).filter(([a])=>!["total","ok"].includes(a)).map(([a,b])=>(STATE[a]||a)+": "+b).join(" · "))));panel.append(kinds);
 const f=el("form"),q=input("studio-health-query",t("Nome o argomento","Name or topic")),s=el("button",t("Mostra storico","Show history"),"studio-primary");s.type="submit";add(f,label(t("Cerca controlli","Search checks"),q),s);f.onsubmit=e=>{e.preventDefault();lastRows=searchRows(q.value,"","","","relevance",false,false);page=0;renderRows()};panel.append(f,add(el("p"),link("REST health",codeURL+"/api/v1/health")));
 });
}
function open(id){mode=id;sequence++;updateTabs();panel.replaceChildren();result.replaceChildren();status("");if(id==="search")searchPanel();else if(id==="zero")zeroPanel();else if(id==="compare")comparePanel();else healthPanel()}
open("search");
