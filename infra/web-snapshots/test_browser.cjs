const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
(async()=>{
 const calls=[];let mode='good';
 const original=async (input,init)=>{
   const url=String(input);calls.push(url);
   if(url.startsWith('https://pxkdnerlrxzbpmagkhhu.supabase.co/rest/v1/cfb_web_snapshots')){
     if(mode==='bad')return new Response('',{status:503});
     return Response.json([{payload:{rankings:[{id:1}]},expires_at:new Date(Date.now()+(mode==='expired'?-1000:60000)).toISOString()}]);
   }
   return Response.json({live:true});
 };
 const ctx={window:{fetch:original},location:new URL('https://cfb.example'),URL,Headers,Response,AbortController,DOMException,setTimeout,clearTimeout,Date,Map,Set};
 vm.runInNewContext(fs.readFileSync(__dirname+'/browser.js','utf8'),ctx);
 let r=await ctx.window.fetch('/api/display-overview?v=123');
 assert.equal(r.headers.get('x-cfb-data-source'),'scheduled-snapshot');
 assert.deepEqual(await r.json(),{rankings:[{id:1}]});
 assert.equal(calls.length,1);
 mode='expired';r=await ctx.window.fetch('/api/postseason');assert.deepEqual(await r.json(),{live:true});
 mode='bad';r=await ctx.window.fetch('/api/polls');assert.deepEqual(await r.json(),{live:true});
 mode='good';for(const [url,opts] of [['/api/postseason',{method:'POST'}],['/api/team?id=1'],['/api/display-overview?season=2025'],['/api/postseason',{headers:{Authorization:'Bearer xyz'}}],['https://other.example/api/postseason']]){
   const n=calls.length;r=await ctx.window.fetch(url,opts);assert.deepEqual(await r.json(),{live:true});assert.equal(calls.length,n+1);
 }
 const n=calls.length;await Promise.all(Array.from({length:5},()=>ctx.window.fetch('/api/polls')));assert.equal(calls.length,n+1);
 const c=new AbortController();c.abort();await assert.rejects(ctx.window.fetch('/api/polls',{signal:c.signal}),{name:'AbortError'});
 console.log('PASS: fresh cache, expiration, source failure, five passthrough cases, coalescing and cancellation');
})().catch(e=>{console.error(e);process.exit(1)})
