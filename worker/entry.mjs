/** Deployment entry: pre-bundled immutable metadata, no per-request JSON parsing. */
import catalog from "./generated-catalog.mjs";
import index from "./generated-index.mjs";
import {handler,warmSearch} from "./worker.mjs";
warmSearch(index);
const serve=handler(async name=>{
  if(name==="catalog")return catalog;
  if(name==="index")return index;
  throw new Error("Invalid asset");
});
export default {async fetch(request,env){
  return (await serve(request))??env.ASSETS.fetch(request);
}};
