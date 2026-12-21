-- Apply only after the snapshot Edge Function is deployed and tested.
select cron.schedule('cfb-web-snapshots-26','7,17,27,37,47,57 * * * *',$cmd$
  select net.http_post(
    url:='https://pxkdnerlrxzbpmagkhhu.supabase.co/functions/v1/cfb-web-snapshots',
    headers:=jsonb_build_object('Content-Type','application/json','x-cfb-worker-token',(select secret::text from cfb.worker_auth limit 1)),
    body:='{}'::jsonb,timeout_milliseconds:=120000)
$cmd$);
