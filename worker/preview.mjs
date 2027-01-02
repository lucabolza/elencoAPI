import {playground} from "./playground.mjs";
import catalog from "./generated-catalog.mjs";
import index from "./generated-index.mjs";
import {handler,warmSearch} from "./worker.mjs";
warmSearch(index);
const serve=handler(async name=>name==="catalog"?catalog:index);
const origin="https://lucabolza.github.io/elencoAPI/";
export default {async fetch(request){
  const u=new URL(request.url);
  if(u.pathname==="/playground" && request.method==="GET")return playground();
  const response=await serve(request);
  if(response)return response;
  if(u.pathname==="/")return Response.redirect(origin,302);
  if(u.pathname==="/studio"&&request.method==="GET")return Response.redirect(origin+"discover/"+(u.searchParams.get("lang")==="en"?"en":"it")+"/studio.html",302);
  if(["/api/v1/catalog.json","/api/v1/index.json","/api/v1/openapi.json","/api/v1/quality.json","/api/v1/taxonomy.json","/api/v1/sources.json","/api/v1/paid-candidates.json"].includes(u.pathname))return Response.redirect(origin+u.pathname.slice(1),302);
  return new Response("Not found",{status:404});
}};
