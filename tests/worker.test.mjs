import assert from "node:assert/strict";
import {test} from "node:test";
import {readFile} from "node:fs/promises";
import {handler,search,rpc} from "../worker/worker.mjs";
const index=JSON.parse(await readFile(new URL("../_sito/api/v1/index.json",import.meta.url)));
const catalog=JSON.parse(await readFile(new URL("../_sito/api/v1/catalog.json",import.meta.url)));
const load=async key=>key==="catalog"?catalog:index;
const call=handler(load);
const rpcRequest=(method,params={},id=1,headers={})=>new Request("https://ronzapi.example/mcp",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json, text/event-stream",...headers},body:JSON.stringify({jsonrpc:"2.0",id,method,params})});
test("real catalogue: metadata and uniqueness",()=>{
 assert.ok(index.count>4000);assert.equal(catalog.count,index.count);assert.equal(new Set(index.items.map(x=>x.id)).size,index.count);
 assert.ok(catalog.items.every(x=>x.provider_license==="unverified"));
});
test("search bilingual, bounded, and reported auth",()=>{
 for(const q of ["weather","meteo","football","calcio"]){const r=search(index,{q,limit:10,auth:"none"});assert.ok(r.total>0,q);assert.ok(r.items.every(x=>x.auth==="none"));assert.ok(r.items.length<=10);}
 assert.throws(()=>search(index,{limit:51}));
 assert.throws(()=>search(index,{limit:"-1"}));
 assert.throws(()=>search(index,{state:"unknown-state"}));
});
test("REST stats, lookup, paging, methods",async()=>{
 const stats=await (await call(new Request("https://ronzapi.example/api/v1/stats"))).json();
 assert.equal(stats.count,index.count);
 const p=await (await call(new Request("https://ronzapi.example/api/v1/search?q=meteo&limit=3"))).json();
 assert.ok(p.total>0);assert.equal(p.items.length,3);
 const r=await call(new Request("https://ronzapi.example/api/v1/apis/"+p.items[0].id));
 assert.equal(r.status,200);assert.equal((await r.json()).id,p.items[0].id);
 assert.equal((await call(new Request("https://ronzapi.example/api/v1/apis/not-a-real-entry"))).status,404);
 assert.equal((await call(new Request("https://ronzapi.example/api/v1/search?url=https://example.com"))).status,400);
 assert.equal((await call(new Request("https://ronzapi.example/api/v1/search",{method:"POST"}))).status,405);
});
test("MCP initialize, tool discovery and tool calls",async()=>{
 const init=await (await call(rpcRequest("initialize",{protocolVersion:"2025-11-25"}))).json();
 assert.equal(init.result.protocolVersion,"2025-11-25");
 const listed=await (await call(rpcRequest("tools/list"))).json();
 assert.equal(listed.result.tools.length,12);
 const res=await (await call(rpcRequest("tools/call",{name:"find_free_apis",arguments:{q:"weather",limit:2}}))).json();
 assert.ok(res.result.structuredContent.items.every(x=>x.auth==="none"));
 const mcp=await rpc({jsonrpc:"2.0",id:2,method:"tools/call",params:{name:"search_mcp_servers",arguments:{limit:2}}},load);
 assert.ok(mcp.result.structuredContent.items.every(x=>x.kind==="mcp"));
 const bad=await (await call(rpcRequest("tools/call",{name:"search_apis",arguments:{url:"http://127.0.0.1"}}))).json();
 assert.equal(bad.result.isError,true);
});
test("MCP protocol errors and origin",async()=>{
 assert.equal((await call(rpcRequest("ping",{},1,{Origin:"https://other.example"}))).status,403);
 assert.equal((await call(new Request("https://ronzapi.example/mcp"))).status,405);
 const invalid=await (await call(rpcRequest("unknown"))).json();assert.equal(invalid.error.code,-32601);
 const n=await call(new Request("https://ronzapi.example/mcp",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized"})}));assert.equal(n.status,202);
 const large=await call(rpcRequest("ping",{a:"x".repeat(17000)}));assert.equal(large.status,413);
});

test("documented pricing search and MCP",async()=>{
 const matches=search(index,{pricing:"free_tier"});
 assert.ok(matches.total>=2);
 assert.ok(matches.items.every(x=>x.pricing==="free_tier"));
 assert.throws(()=>search(index,{pricing:"unverified-word"}));
 const rest=await (await call(new Request("https://ronzapi.example/api/v1/search?pricing=noncommercial"))).json();
 assert.ok(rest.total>0);assert.ok(rest.items.every(x=>x.pricing==="noncommercial"));
 const res=await rpc({jsonrpc:"2.0",id:2,method:"tools/call",params:{name:"search_apis",arguments:{pricing:"free_tier"}}},load);
 assert.ok(res.result.structuredContent.items.every(x=>x.pricing==="free_tier"));
});
test("development-only resources are distinguishable from ordinary free tiers",()=>{
 const dev=search(index,{pricing:"development_only"});
 assert.ok(dev.items.some(x=>x.name==="TheMealDB"));
 assert.ok(dev.items.some(x=>x.name==="TheCocktailDB"));
 assert.ok(dev.items.every(x=>x.pricing==="development_only"));
 assert.ok(search(index,{pricing:"free_tier",limit:50}).items.every(x=>x.pricing!=="development_only"));
});

test("shared natural-language search and hard intent filters",()=>{
  const trains=search(index,{q:"treni senza chiave",limit:20});
  assert.ok(trains.total>0); assert.ok(trains.items.every(r=>r.auth==="none"));
  assert.ok(search(index,{q:"che tempo fa a Roma",limit:5}).total>0);
  assert.equal(search(index,{q:"treni senza chiave",auth:"api_key"}).total,0);
  assert.ok(search(index,{q:"meteo con esempio",limit:10}).items.every(r=>r.test_kind==="example"&&r.state==="ok"));
});
test("documented free and compare tools do not claim unknown costs",async()=>{
  const res=await rpc({jsonrpc:"2.0",id:2,method:"tools/call",params:{name:"find_documented_free_apis",arguments:{limit:10}}},load);
  assert.ok(res.result.structuredContent.items.length>0);
  assert.ok(res.result.structuredContent.items.every(r=>["free_access","free_tier"].includes(r.pricing)));
  const ids=index.items.slice(0,2).map(r=>r.id);
  const a=await call(new Request("https://ronzapi.example/api/v1/compare?ids="+ids.join(",")));
  assert.equal(a.status,200);assert.equal((await a.json()).items.length,2);
  assert.equal((await call(new Request("https://ronzapi.example/api/v1/compare?ids="+ids[0]))).status,400);
  const b=await call(new Request("https://ronzapi.example/api/v1/alternatives/"+ids[0]));
  assert.equal(b.status,200);assert.ok((await b.json()).items.every(r=>r.id!==ids[0]));
});

test("dynamic OpenAPI matches public REST routes",async()=>{
 const schema=await (await call(new Request("https://ronzapi.example/api/v1/dynamic-openapi.json"))).json();
 assert.equal(schema.openapi,"3.1.0");assert.equal(schema.servers[0].url,"https://ronzapi.example");
 for(const route of ["/api/v1/search","/api/v1/compare","/api/v1/alternatives/{id}"])assert.ok(schema.paths[route]?.get);
});
test("modern stateless MCP discovery and tool calls preserve legacy compatibility",async()=>{
 const modern="2026-07-28",meta={"io.modelcontextprotocol/protocolVersion":modern,"io.modelcontextprotocol/clientInfo":{name:"test",version:"1"},"io.modelcontextprotocol/clientCapabilities":{}};
 const req=(method,params={},headers={})=>rpcRequest(method,{...params,_meta:meta},1,{"MCP-Protocol-Version":modern,"Mcp-Method":method,...headers});
 const d=await (await call(req("server/discover"))).json();
 assert.equal(d.result.resultType,"complete");assert.ok(d.result.supportedVersions.includes(modern));
 const r=await (await call(req("tools/call",{name:"search_apis",arguments:{q:"weather",limit:2}},{"Mcp-Name":"search_apis"}))).json();
 assert.equal(r.result.resultType,"complete");assert.ok(r.result.structuredContent.items.length>0);
 assert.equal((await call(req("tools/list",{},{"Mcp-Method":"wrong"}))).status,400);
 assert.equal((await call(req("unknown/method"))).status,404);
 assert.equal((await call(req("tools/call",{name:"search_apis"}))).status,400);
});
test("taxonomy preserves all category IDs and tags match browser implementation",async()=>{
 const {taxonomyTags}=await import("../taxonomy.mjs"),tax=index.search_config.taxonomy;
 assert.deepEqual(tax.groups.flatMap(g=>g.categories).sort((a,b)=>a-b),Array.from({length:54},(_,i)=>i));
 for(const r of index.items)assert.deepEqual(r.topics,taxonomyTags(tax,r.category_id,r.name,r.description.it,r.description.en));
 const res=search(index,{topic:"rail",limit:10});
 assert.ok(res.total>0);assert.ok(res.items.every(r=>r.topics.includes("rail")));
 assert.throws(()=>search(index,{topic:"not-existing"}));
 assert.ok(search(index,{group:"travel",limit:10}).items.every(r=>[27,47,48,50].includes(r.category_id)));
 assert.equal(search(index,{topic:"mcp",limit:50}).total,index.items.filter(r=>r.kind==="mcp").length);
 const licensed=search(index,{data_license:"documented",limit:50});assert.ok(licensed.total>0);assert.ok(licensed.items.every(r=>r.data_license!=="unverified"));
});
test("project planner recognises separate components, with strict free filters",async()=>{
 const req=await call(new Request("https://ronzapi.example/api/v1/project?q=voli%20hotel%20treni%20meteo&free_only=true"));
 assert.equal(req.status,200);const plan=await req.json();
 for(const id of ["flights","lodging","rail","weather"])assert.ok(plan.components.some(c=>c.id===id),id);
 assert.ok(plan.components.flatMap(c=>c.items).every(r=>["free_access","free_tier"].includes(r.pricing)));
 const relaxed=await (await call(new Request("https://ronzapi.example/api/v1/project?q=voli%20hotel%20treni%20meteo&free_only=false"))).json();
 assert.ok(relaxed.components.flatMap(c=>c.items).length>0);
 const m=await rpc({jsonrpc:"2.0",id:2,method:"tools/call",params:{name:"plan_project",arguments:{q:"calcio e meteo",free_only:true}}},load);
 assert.ok(m.result.structuredContent.components.some(c=>c.id==="football"));
});
test("related APIs prioritize shared topics, exclude source and expose match basis",async()=>{
 const {relatedCandidates}=await import("../taxonomy.mjs");
 const a={id:"a",name:"A",kind:"api",category_id:48,topics:["rail"]};
 const list=[a,{id:"b",name:"B",kind:"api",category_id:48,topics:[]},{id:"c",name:"C",kind:"api",category_id:27,topics:["rail"]},{id:"d",name:"D",kind:"mcp",category_id:48,topics:["rail"]}];
 assert.deepEqual(relatedCandidates(list,a).map(x=>[x.id,x.match_basis]),[["c","shared_topics"],["b","same_category"]]);
 const source=index.items.find(r=>r.name==="Digitraffic");
 const r=await (await call(new Request("https://ronzapi.example/api/v1/alternatives/"+source.id+"?limit=5"))).json();
 assert.ok(r.items.length>0&&r.items.length<=5);assert.ok(r.items[0].match_topics.length>0);
 assert.ok(r.items.every(x=>x.id!==source.id&&x.kind===source.kind));
 assert.ok(r.items.every(x=>!Object.keys(x).some(k=>["_n","_d","_c"].includes(k))));
});

test("health history is bounded and separates documentation",async()=>{
 const h=await (await call(new Request("https://ronzapi.example/api/v1/health"))).json();
 assert.equal(h.coverage.total,index.count);assert.ok(h.kinds.documentation.total>0);
 const src=index.items.find(r=>r.history?.length);assert.ok(src);
 const item=await (await call(new Request("https://ronzapi.example/api/v1/health/"+src.id))).json();
 assert.equal(item.observations,src.history.length);assert.ok(item.observations<=30);
 assert.equal(Object.values(item.counts).reduce((a,b)=>a+b,0),item.observations);
 const reply=await rpc({jsonrpc:"2.0",id:2,method:"tools/call",params:{name:"get_catalogue_health",arguments:{}}},load);
 assert.equal(reply.result.structuredContent.coverage.total,index.count);
});
test("zero cost plan excludes unknowns and limited tiers by default",async()=>{
 const path="https://ronzapi.example/api/v1/zero-cost?q=voli%20treni%20meteo";
 const a=await (await call(new Request(path))).json();
 assert.ok(a.coverage.detected>=3);assert.ok(a.components.flatMap(c=>c.items).every(r=>r.pricing==="free_access"));
 const b=await (await call(new Request(path+"&allow_tiers=true&require_documented_license=true"))).json();
 assert.ok(b.components.flatMap(c=>c.items).every(r=>["free_access","free_tier"].includes(r.pricing)&&r.data_license!=="unverified"));
 assert.equal((await call(new Request(path+"&allow_tiers=yes"))).status,400);
 const rpcResult=await rpc({jsonrpc:"2.0",id:2,method:"tools/call",params:{name:"plan_zero_cost",arguments:{q:"calcio"}}},load);
 assert.ok(rpcResult.result.structuredContent.coverage.detected>0);
});
