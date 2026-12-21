/* Public website snapshots. Existing API remains the recovery path.
 * Requests with arbitrary filters, private headers, mutations or worker paths are unchanged.
 * A stale or invalid snapshot never substitutes for a refreshed response. */
(()=>{
  'use strict';
  const original=window.fetch.bind(window);
  const db='https://pxkdnerlrxzbpmagkhhu.supabase.co/rest/v1/cfb_web_snapshots';
  const KEY='__SUPABASE_PUBLISHABLE_KEY__';
  const routes=new Set(['display-overview','postseason','polls']);
  const pending=new Map();
  function snapshot(route){
    if(pending.has(route))return pending.get(route);
    const p=(async()=>{
      const endpoint=new URL(db);
      endpoint.searchParams.set('route','eq.'+route);
      endpoint.searchParams.set('select','payload,fetched_at,expires_at');
      const controller=new AbortController(), timer=setTimeout(()=>controller.abort(),3500);
      try {
        const result=await original(endpoint,{headers:{apikey:KEY},signal:controller.signal,cache:'no-store'});
        if(!result.ok)return null;
        const data=await result.json(),row=data?.[0];
        if(!row||!row.payload||Date.parse(row.expires_at)<=Date.now()||!Number.isFinite(Date.parse(row.expires_at)))return null;
        return JSON.stringify(row.payload);
      } catch {return null} finally {clearTimeout(timer)}
    })();
    pending.set(route,p);
    p.finally(()=>{if(pending.get(route)===p)pending.delete(route)});
    return p;
  }
  window.fetch=async function(input,init){
    let u;
    try{u=new URL(typeof input==='string'||input instanceof URL?input:input.url,location.href)}catch{return original(input,init)}
    const method=(init?.method||input?.method||'GET').toUpperCase();
    const route=u.pathname.slice(5);
    if(u.origin!==location.origin||!u.pathname.startsWith('/api/')||!routes.has(route)||method!=='GET'||init?.body||Array.from(u.searchParams.keys()).some(k=>k!=='v')|| (u.searchParams.has('v')&&!/^\d+$/.test(u.searchParams.get('v'))))return original(input,init);
    const requestHeaders=new Headers(init?.headers||input?.headers);
    if(requestHeaders.has('authorization')||requestHeaders.has('x-cfb-worker-token'))return original(input,init);
    const signal=init?.signal||input?.signal;
    if(signal?.aborted)throw signal.reason||new DOMException('Aborted','AbortError');
    const body=await snapshot(route);
    if(signal?.aborted)throw signal.reason||new DOMException('Aborted','AbortError');
    if(body!==null)return new Response(body,{status:200,headers:{'content-type':'application/json','x-cfb-data-source':'scheduled-snapshot'}});
    return original(input,init);
  };
})();
