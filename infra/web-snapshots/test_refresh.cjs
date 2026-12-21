const fs=require('node:fs'),{stripTypeScriptTypes}=require('node:module'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=stripTypeScriptTypes(fs.readFileSync(__dirname+'/refresh-worker.ts','utf8'),{mode:'strip'});
let handler,attempts=[];
const env={get:()=> 'https://db.test'};
const fetch=async(url,opts)=>{
 if(url.includes('cfb_worker_authorized'))return Response.json(true);
 if(url.endsWith('/cfb-feed')){attempts.push(url);return Response.json({}, {status:502});}
 if(url.endsWith('/api/overview')){attempts.push(url);return Response.json({generated_at:new Date().toISOString(),model_version:'score-schedule-2026-v1',games:Array(400).fill({state:'post',week:1,id:'1',home_id:'2',away_id:'3',date:new Date().toISOString()}),rankings:Array(100).fill({}),predictions:[]})}
 if(url.includes('cfb_publish_snapshot'))return Response.json({run_id:'test'});
 if(url.includes('cfb_lock_challenger'))return Response.json({predictions:0,training_games:20});
 if(url.includes('cfb_ingest_supplements'))return Response.json({});
 if(url.includes('/api/postseason')||url.includes('/api/cfp'))return Response.json({}, {status:503});
 if(url.includes('api.collegefootballdata.com'))return Response.json([]);
 throw Error('unexpected route '+url);
};
vm.runInNewContext(source,{Deno:{env,serve:fn=>handler=fn},fetch,Response,AbortSignal,Date,Number,String,Array,Set,Math,JSON,Error,Object,setTimeout:fn=>fn()});
(async()=>{const r=await handler(new Request('https://test',{method:'POST',headers:{'x-cfb-worker-token':'ok'}})),body=await r.json();assert.equal(r.status,200);assert.equal(body.health.prediction_ingestion.route,'/api/overview');assert.equal(attempts.length,2);assert.equal((await handler(new Request('https://test',{method:'POST'}))).status,403);console.log('PASS refresh fallback and authorization')})().catch(e=>{console.error(e);process.exit(1)});
