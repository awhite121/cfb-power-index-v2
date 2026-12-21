-- Public, read-only copies of existing website responses. No forecast rows are changed.
begin;
create table if not exists public.cfb_web_snapshots (
  route text primary key check (route in ('display-overview','postseason','polls')),
  payload jsonb not null check(jsonb_typeof(payload)='object'),
  fetched_at timestamptz not null,
  expires_at timestamptz not null check(expires_at>fetched_at),
  source_revision text not null
);
alter table public.cfb_web_snapshots enable row level security;
revoke all on public.cfb_web_snapshots from public,anon,authenticated;
grant select on public.cfb_web_snapshots to anon,authenticated;
grant select,insert,update on public.cfb_web_snapshots to service_role;
create policy cfb_web_snapshot_public_read on public.cfb_web_snapshots for select to anon,authenticated using (true);
create table if not exists cfb.web_snapshot_leases (
  route text primary key, last_attempt_at timestamptz not null
);
alter table cfb.web_snapshot_leases enable row level security;
revoke all on cfb.web_snapshot_leases from public,anon,authenticated;
create or replace function public.cfb_claim_web_snapshots()
returns table(route text,revision text,ttl_minutes integer)
language plpgsql security definer set search_path='' as $$
declare rev text; playing boolean; r record;
begin
 if not pg_try_advisory_xact_lock(26012201) then return; end if;
 select md5(coalesce(string_agg(concat_ws('|',g.game_id,g.kickoff,g.home_id,g.away_id,g.status,g.home_score,g.away_score),',' order by g.game_id),'')) into rev from cfb.games g where season=2026;
 select rev||':'||coalesce(max(generated_at)::text,'') into rev from cfb.game_predictions p join cfb.games g using(game_id) where g.season=2026;
 select exists(select 1 from cfb.games where season=2026 and status<>'post' and kickoff between now()-interval '6 hours' and now()+interval '1 hour') into playing;
 for r in select x.name,x.rev,x.ttl from (values
  ('display-overview',rev,case when playing then 30 else 180 end),
  ('postseason',rev,case when playing then 30 else 180 end),
  ('polls','polls',360)
 ) x(name,rev,ttl)
 left join public.cfb_web_snapshots s on s.route=x.name
 left join cfb.web_snapshot_leases l on l.route=x.name
 where (l.last_attempt_at is null or l.last_attempt_at<now()-interval '8 minutes')
 and (s.route is null or s.source_revision<>x.rev or s.expires_at<now()+interval '10 minutes')
 loop
  insert into cfb.web_snapshot_leases as l(route,last_attempt_at) values(r.name,now())
  on conflict on constraint web_snapshot_leases_pkey do update set last_attempt_at=excluded.last_attempt_at;
  route:=r.name; revision:=r.rev; ttl_minutes:=r.ttl; return next;
 end loop;
end $$;
revoke all on function public.cfb_claim_web_snapshots() from public,anon,authenticated;
grant execute on function public.cfb_claim_web_snapshots() to service_role;
-- Compare all known postseason finals with exact identities, scores and final status.
create or replace function public.cfb_validate_web_finals(items jsonb)
returns boolean language sql stable security definer set search_path='' as $$
 select not exists(
 select 1 from cfb.games g where g.season=2026 and g.week>=16 and g.status='post'
 and not exists(select 1 from jsonb_to_recordset(items) x(id text,home_id text,away_id text,home_score numeric,away_score numeric,state text)
 where x.id=g.game_id and x.home_id=g.home_id and x.away_id=g.away_id and x.state='post' and x.home_score=g.home_score and x.away_score=g.away_score)
 )
$$;
revoke all on function public.cfb_validate_web_finals(jsonb) from public,anon,authenticated;
grant execute on function public.cfb_validate_web_finals(jsonb) to service_role;
commit;
