const url=Deno.env.get("SUPABASE_URL")!,key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
async function rpc(n:string,p:unknown){const r=await fetch(url+"/rest/v1/rpc/"+n,{method:"POST",headers:{apikey:key,Authorization:"Bearer "+key,"Content-Type":"application/json"},body:JSON.stringify(p)});if(!r.ok)throw Error(n+" "+r.status);const t=await r.text();return t?JSON.parse(t):null}
Deno.serve(async req=>{
if(req.method!=="POST")return new Response("POST only",{status:405});
const token=req.headers.get("x-cfb-worker-token");if(!token)return new Response("Forbidden",{status:403});
try{if(!await rpc("cfb_worker_authorized",{token}))return new Response("Forbidden",{status:403})}catch{return new Response("Authorization unavailable",{status:503})}
try{
const base="https://cfb-power-index-live-2026.vercel.app"; let p:any=null;let last="";let endpoint="";
const routes=["/cfb-feed","/api/overview"];
for(let i=0;i<routes.length;i++){
  try{
    const route=routes[i],res=await fetch(base+route,{headers:{Accept:"application/json","x-cfb-snapshot-refresh":"1"},signal:AbortSignal.timeout(i===0?30000:35000)});
    if(!res.ok){last="HTTP "+res.status;await res.body?.cancel()}
    else{
      const candidate=await res.json(),age=Date.now()-Date.parse(candidate.generated_at);
      if(!Number.isFinite(age)||age< -60000||age>20*60000)throw Error("Stale or missing snapshot timestamp");
      if(candidate.model_version!=="score-schedule-2026-v1"||!Array.isArray(candidate.games)||!Array.isArray(candidate.rankings)||!Array.isArray(candidate.predictions)||candidate.rankings.length<100||candidate.games.filter((g:any)=>g.state==="post").length<400)throw Error("Invalid or incomplete snapshot");
      p=candidate;endpoint=route;break;
    }
  }catch(e){last=String(e)}
  if(i+1<routes.length)await new Promise(resolve=>setTimeout(resolve,1500));
}
if(!p)throw Error("Both snapshot routes unavailable: "+last);
p.games=p.games.map((g:any)=>({...g,week:Math.trunc(Number(g.week)),home_id:String(g.home_id),away_id:String(g.away_id),id:String(g.id)})).filter((g:any)=>Number.isFinite(g.week)&&Number.isFinite(Date.parse(g.date)));
p.predictions=p.predictions.filter((x:any)=>Number.isFinite(x.margin)&&Number.isFinite(x.probability)&&x.probability>=0&&x.probability<=1&&Date.parse(x.date)>Date.now()+300000);
const published=await rpc("cfb_publish_snapshot",{payload:p});
const health:Record<string,any>={prediction_ingestion:{status:"ok",route:endpoint,games:p.games.length,predictions:p.predictions.length}};
let challenger=null;
try{challenger=await rpc("cfb_lock_challenger",{rid:published.run_id});health.challenger={status:"ok",predictions:challenger.predictions,training_games:challenger.training_games}}catch{health.challenger={status:"failed"}}
const json=async(path:string,ms=12000)=>{const a=await fetch(base+path,{signal:AbortSignal.timeout(ms),headers:{Accept:"application/json"}});if(!a.ok)throw Error("HTTP "+a.status);return await a.json()};
const supplement=async()=>{
 let playoff=null,transfer_summary=null;const availability:any[]=[];
 const games=p.games.filter((g:any)=>g.state==="pre"&&Date.parse(g.date)>Date.now()&&Date.parse(g.date)<Date.now()+7*86400000);
 const ids=[...new Set<string>(games.flatMap((g:any)=>[String(g.home_id),String(g.away_id)]))].filter(x=>/^\d+$/.test(x)).slice(0,32);
 const teamGame:Record<string,any>={};for(const g of games)for(const id of [g.home_id,g.away_id])teamGame[String(id)]={game_id:String(g.id),kickoff:g.date};
 const poll=async()=>{try{const d=await json("/api/postseason",20000);const seeds=d.seeds||[],probs=d.probabilities||[];if(d.status==="official"&&seeds.length===12&&new Set(seeds.map((x:any)=>x.id)).size===12&&probs.length===12&&Math.abs(probs.reduce((s:number,x:any)=>s+Number(x.champion),0)-1)<0.00001){health.cfp={status:"ok",mode:"official_fixed_bracket",selection_date:d.selection_date,method:"exact bracket probability propagation",teams:seeds.length,games:d.games?.length||0};return}}catch{}try{const d=await json("/api/cfp",15000);if(d.field?.length===12&&d.simulations>=1000&&!d.scenario?.points){playoff=d;health.cfp={status:"ok",simulations:d.simulations,as_of:d.generated_at}}else health.cfp={status:"unavailable"}}catch{health.cfp={status:"unavailable"}}};
 const injury=async()=>{let next=0;await Promise.all(Array.from({length:5},async()=>{while(next<ids.length){const id=ids[next++];try{const d=await json("/api/team?id="+id,12000);const a=d.injuries||{};availability.push({team_id:id,report:{...teamGame[id],retrieved_at:a.retrieved_at||new Date().toISOString(),source:a.source,status:a.status||"unavailable",rows:Array.isArray(a.rows)?a.rows:[],failures:a.failures||[]}})}catch{availability.push({team_id:id,report:{...teamGame[id],status:"unavailable",rows:[],source:"team API"}})}}}));health.availability={status:availability.some(a=>a.report.rows.length)?"partial":"no_report_rows",teams_checked:availability.length,teams_with_rows:availability.filter(a=>a.report.rows.length).length,teams_requested:ids.length}};
 const portal=async()=>{const cfbd=Deno.env.get("CFBD_API_KEY")||Deno.env.get("COLLEGEFOOTBALLDATA_API_KEY");if(!cfbd){health.transfer_2027={status:"credentials_required",source:"CFBD"};return}try{const a=await fetch("https://api.collegefootballdata.com/player/portal?year=2027",{headers:{Authorization:"Bearer "+cfbd,Accept:"application/json"},signal:AbortSignal.timeout(12000)});if(!a.ok){health.transfer_2027={status:"unavailable",http_status:a.status};return}const rows=await a.json();if(!Array.isArray(rows))throw Error("invalid source");const teams:Record<string,{arrivals:number,departures:number}>={};const get=(t:string)=>teams[t]??=( {arrivals:0,departures:0});let committed=0;for(const v of rows){if(typeof v.origin==="string"&&v.origin.trim())get(v.origin).departures++;if(typeof v.destination==="string"&&v.destination.trim()){get(v.destination).arrivals++;committed++}}transfer_summary={cycle:2027,source:"CollegeFootballData",count:rows.length,committed,teams:Object.entries(teams).map(([team,v])=>({team,...v,net_moves:v.arrivals-v.departures})).sort((a,b)=>b.arrivals-a.arrivals)};health.transfer_2027={status:"ok",count:rows.length}}catch{health.transfer_2027={status:"unavailable"}}};
 await Promise.all([poll(),injury(),portal()]);
 health.email_delivery={status:Deno.env.get("RESEND_API_KEY")&&Deno.env.get("CFB_EMAIL_FROM")?"sender_configured_unverified":"sender_setup_required"};
 await rpc("cfb_ingest_supplements",{rid:published.run_id,playoff,availability,transfer_summary,health});
};
try{await supplement()}catch{ /* baseline forecast is already committed; do not falsely log it as failed */ }
return Response.json({...published,challenger,health});
}catch(e){const msg=String(e).slice(0,180);try{await rpc("cfb_log_worker_failure",{reason:msg})}catch{}return Response.json({error:msg},{status:503})}
})
