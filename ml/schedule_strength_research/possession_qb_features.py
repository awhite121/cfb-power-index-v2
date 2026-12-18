"""Point-in-time drive, passer and recruiting proxy features; no production writes."""
import json,re,unicodedata
from pathlib import Path
import numpy as np
import pandas as pd
D=Path('data')
NAMES=['possession scoring margin','possession EPA margin','possession yards margin','field position margin','tempo rating interaction','pace gap','QB recent EPA/attempt gap','QB season EPA/attempt gap','QB continuity gap','QB returning attempts gap','recruiting prior gap','recruiting early interaction']
FAMILIES={'drive':list(range(6)),'qb':list(range(6,10)),'talent':list(range(10,12))}
def norm(v):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',str(v)).lower())
def load(y):
 s=pd.read_csv(D/f'schedule_{y}.csv');s=s[s.completed==True].copy();s['t']=pd.to_datetime(s.start_date,utc=True).astype('int64')//10**9
 ledger=pd.concat([s[['game_id','week','t','home_id','away_id','home_points','away_points']].rename(columns={'home_id':'team_id','away_id':'opponent_id','home_points':'pf','away_points':'pa'}),s[['game_id','week','t','home_id','away_id','home_points','away_points']].rename(columns={'away_id':'team_id','home_id':'opponent_id','away_points':'pf','home_points':'pa'})]);ledger=ledger.drop_duplicates(['game_id','team_id'])
 a=pd.read_parquet(D/f'advanced_{y}.parquet',columns=['game_id','team_id','opponent_id','points_for','points_against','scrimmage_plays','EPA_overall_off'])
 a=a.merge(ledger,on=['game_id','team_id','opponent_id'],validate='one_to_one');a=a[(a.points_for==a.pf)&(a.points_against==a.pa)]
 a=a[a.groupby('game_id').game_id.transform('size')==2]
 d=pd.read_parquet(D/f'drives_{y}.parquet').rename(columns={'pos_team_id':'team_id'}).drop(columns=['week','season'])
 a=a.merge(d,on=['game_id','team_id'],validate='one_to_one');a=a[(a.drives>0)&np.isfinite(a.EPA_overall_off)&np.isfinite(a.avg_start_ep)&np.isfinite(a.yards_per_drive)]
 a=a[a.groupby('game_id').game_id.transform('size')==2].copy()
 a['ppd']=a.pf/a.drives;a['epd']=a.EPA_overall_off/a.drives
 p=pd.read_parquet(D/f'passing_{y}.parquet',columns=['game_id','pos_team_id','passer_player_name','Att','EPA']).rename(columns={'pos_team_id':'team_id'})
 p=p.merge(ledger[['game_id','team_id','week','t']],on=['game_id','team_id'],validate='many_to_one');p=p[(p.Att>0)&np.isfinite(p.EPA)&p.passer_player_name.notna()].copy();p['name']=p.passer_player_name.map(norm);p=p[~p.name.isin(['team','unknown',''])]
 return a,p
def adjust(a,week):
 teams=sorted(set(a.team_id)|set(a.opponent_id));ix={v:i for i,v in enumerate(teams)};n=len(teams)
 if not n:return {},12.
 z=np.zeros((len(a),2*n));z[np.arange(len(a)),a.team_id.map(ix)]=1;z[np.arange(len(a)),a.opponent_id.map(ix)+n]=1
 w=2.**(-(week-a.week.to_numpy())/8);y=a[['ppd','epd','yards_per_drive','avg_start_ep']].to_numpy();mu=np.average(y,axis=0,weights=w)
 # Two-way offense and defense, shrunk toward league average (four team-games).
 b=np.linalg.solve(z.T@(z*w[:,None])+4*np.eye(2*n),z.T@(w[:,None]*(y-mu)))
 rates={};
 for t,i in ix.items():
  m=a.team_id==t
  if m.any():rates[t]=(b[i],b[i+n],float(np.average(a.loc[m,'drives'],weights=w[m])))
 return rates,float(np.average(a.drives,weights=w))
def quarterbacks(p,prev):
 out={}
 for t,g in p.groupby('team_id'):
  last=g[['game_id','t']].drop_duplicates().sort_values('t').tail(3).game_id
  recent=g[g.game_id.isin(last)];leader=recent.groupby('name').Att.sum().idxmax();q=recent[recent.name==leader];season=g[g.name==leader]
  prior=prev[prev.team_id==t];old=prior.groupby('name').Att.sum();returning=float(old.reindex(g.name.unique()).fillna(0).sum()/max(1,old.sum())) if len(old) else np.nan
  out[t]=(q.EPA.sum()/(q.Att.sum()+50),season.EPA.sum()/(season.Att.sum()+75),q.Att.sum()/recent.Att.sum(),returning)
 return out
def main():
 raw=json.load(open('diagnostic_features.json'));rec=pd.read_csv(D/'recruiting_archive.csv');rec['key']=rec.team.map(norm);rec['z']=rec.groupby('year').points.transform(lambda x:(x-x.mean())/x.std())
 schedules=pd.concat([pd.read_csv(D/f'schedule_{y}.csv') for y in range(2022,2027)])
 names=pd.concat([schedules[['home_id','home_team']].set_axis(['id','name'],axis=1),schedules[['away_id','away_team']].set_axis(['id','name'],axis=1)]).drop_duplicates('id').set_index('id').name.map(norm).to_dict()
 aliases={'miamifl':'miami','miamioh':'miamiohio','sanjosestate':'sanjosestate','southernmiss':'southernmississippi','louisianamonroe':'ulm','massachusetts':'umass','connecticut':'uconn','texassanantonio':'utsa','texaselpaso':'utep','northcarolinastate':'ncstate','pittsburgh':'pitt','southerncalifornia':'usc','brighamyoung':'byu'}
 data={y:load(y) for y in range(2022,2027)};print('joined data',[(y,len(a),len(p)) for y,(a,p) in data.items()],flush=True)
 coverage={}
 for y,(a,p) in data.items():
  yr=[r for r in raw if r['season']==y];prev=data[y-1][1] if y>2022 else p.iloc[:0];re=rec[(rec.year<y)&(rec.year>=y-4)].copy();re['w']=.8**(y-1-re.year);tal={k:float(np.average(g.z,weights=g.w)) for k,g in re.groupby('key')}
  def talent(t): 
   k=names.get(t,'');return tal.get(k,tal.get(aliases.get(k,'')))
  for wk in sorted({r['week'] for r in yr}):
   targets=[r for r in yr if r['week']==wk];cut=min(r['t'] for r in targets)-14400
   ad=a[(a.week<wk)&(a.t<cut)];pa=p[(p.week<wk)&(p.t<cut)]
   rates,avg=adjust(ad,wk);qb=quarterbacks(pa,prev)
   for r in targets:
    h,away=int(r['h']),int(r['a']);dv=h in rates and away in rates;qq=h in qb and away in qb;th,ta=talent(h),talent(away);tt=th is not None and ta is not None
    pace=avg;v=[0.]*6
    if dv:
     oh,dh,ph=rates[h];oa,da,pp=rates[away];pace=(ph+pp)/2;diff=oh-oa+da-dh
     v=[pace*diff[0],pace*diff[1],pace*diff[2]/10,diff[3],r['x'][22]*(pace-avg)/3,ph-pp]
    q=[0.]*4
    if qq:
     q=[float(x-z) if np.isfinite(x) and np.isfinite(z) else 0. for x,z in zip(qb[h],qb[away])]
    v+=q+[th-ta,(th-ta)*max(0,1-r['x'][36]/10)] if tt else q+[0.,0.]
    assert len(v)==len(NAMES) and np.isfinite(v).all()
    r['extra']=v;r['context']={'pace':pace,'drive_both':bool(dv),'qb_both':bool(qq),'qb_return_both':bool(qq and np.isfinite(qb[h][3]) and np.isfinite(qb[away][3])),'talent_both':bool(tt),'prior_week_cutoff':cut}
  coverage[y]={k:sum(r['context'][k] for r in yr) for k in ['drive_both','qb_both','qb_return_both','talent_both']};coverage[y]['games']=len(yr)
 Path('enhanced_features.json').write_text(json.dumps(raw,separators=(',',':'),allow_nan=False));Path('enhanced_coverage.json').write_text(json.dumps(coverage,indent=2));print(coverage,flush=True)
if __name__=='__main__':main()
