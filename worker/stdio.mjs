/** Local MCP transport, no credentials or HTTP server needed. */
import {createInterface} from "node:readline";
import {readFile} from "node:fs/promises";
import {rpc} from "./worker.mjs";
const dir=new URL("../_sito/api/v1/",import.meta.url);
const load=async key=>{
  if(!["catalog","index"].includes(key))throw new Error("Invalid asset");
  return JSON.parse(await readFile(new URL(key+".json",dir),"utf8"));
};
const rl=createInterface({input:process.stdin,crlfDelay:Infinity});
for await(const line of rl){
  let result;
  try{result=line.length>16384?{jsonrpc:"2.0",id:null,error:{code:-32600,message:"Request too large"}}:await rpc(JSON.parse(line),load);}
  catch{result={jsonrpc:"2.0",id:null,error:{code:-32700,message:"Parse error"}};}
  if(result!==null)process.stdout.write(JSON.stringify(result)+"\n");
}
