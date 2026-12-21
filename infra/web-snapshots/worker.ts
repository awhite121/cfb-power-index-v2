// Scheduled snapshot publisher. Only public data read from explicit routes is copied.
const root=Deno.env.get("SUPABASE_URL")!,key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const base="https://cfb-power-index-live-2026.vercel.app";
const headers={apikey:key,Authorization:"Bearer "+key,"Content-Type":"application/json"};
async function rpc(n:string,p:unknown={}) {
  const r=await fetch(root+"/rest/v1/rpc/"+n,{method:"POST",headers,body:JSON.stringify(p),signal:AbortSignal.timeout(20000)});
  if(!r.ok)throw Error(n+" HTTP "+r.status);
  return r.json();
}
type Plan={route:string,revision:string,ttl_minutes:number};
function validate(route:string,p:any) {
  if(!p||typeof p!=="object"||Array.isArray(p))throw Error("invalid object");
  if(route==="display-overview"){
    const age=Date.now()-Date.parse(p.generated_at);
    if(!Number.isFinite(age)||age< -60000||age>20*60000||!Array.isArray(p.games)||p.games.length<800||!Array.isArray(p.rankings)||p.rankings.length<100||!Array.isArray(p.predictions)||p.forecast_status!=="ok")throw Error("incomplete overview");
  }else if(route==="postseason"){
    if(p.status!=="official"||p.seeds?.length!==12||new Set(p.seeds.map((s:any)=>s.id)).size!==12||p.games?.length<40||p.probabilities?.length!==12||Math.abs(p.probabilities.reduce((a:number,v:any)=>a+Number(v.champion),0)-1)>1e-5)throw Error("invalid postseason");
  }else if(route==="polls"){
    if(p.ap?.length!==25||p.fpi?.length<100)throw Error("incomplete polls");
  }else throw Error("unknown route");
}
async function publish(p:Plan){
  const route=p.route, path="/api/"+route+(route==="display-overview"?"?v=0":"");
  const r=await fetch(base+path,{headers:{Accept:"application/json","x-cfb-snapshot-refresh":"1"},signal:AbortSignal.timeout(40000)});
  if(!r.ok)throw Error("source HTTP "+r.status);
  const raw=await r.text();
  if(raw.length>3000000)throw Error("oversize snapshot");
  const payload=JSON.parse(raw);validate(route,payload);
  if(route!=="polls"){
    const items=payload.games.filter((g:any)=>(g.status||g.state)==="post").map((g:any)=>({id:String(g.game_id||g.id),home_id:String(g.home_id),away_id:String(g.away_id),home_score:g.home_score,away_score:g.away_score,state:"post"}));
    if(!await rpc("cfb_validate_web_finals",{items}))throw Error("source is missing verified finals");
  }
  const now=new Date();
  const res=await fetch(root+"/rest/v1/cfb_web_snapshots?on_conflict=route",{method:"POST",headers:{...headers,Prefer:"resolution=merge-duplicates,return=minimal"},body:JSON.stringify({route,payload,fetched_at:now.toISOString(),expires_at:new Date(+now+p.ttl_minutes*60000).toISOString(),source_revision:p.revision}),signal:AbortSignal.timeout(20000)});
  if(!res.ok)throw Error("publish HTTP "+res.status);
}
Deno.serve(async req=>{
  if(req.method!=="POST")return new Response("POST only",{status:405});
  const token=req.headers.get("x-cfb-worker-token");
  if(!token)return new Response("Forbidden",{status:403});
  try{
    if(!await rpc("cfb_worker_authorized",{token}))return new Response("Forbidden",{status:403});
    const due:Plan[]=await rpc("cfb_claim_web_snapshots");
    // Run in bounded concurrency; polls, overview and postseason share a container.
    const results=[];
    for(const p of due){try{await publish(p);results.push({route:p.route,status:"ok"})}catch(e){results.push({route:p.route,status:"failed",error:String(e).slice(0,180)})}}
    return Response.json({results},{status:results.some(r=>r.status==="failed")?503:200});
  }catch(e){return Response.json({error:String(e).slice(0,180)},{status:503})}
});
