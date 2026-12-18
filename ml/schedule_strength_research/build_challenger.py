"""Chronological CFB research. Run from ml or pass --data-dir with source files.
No live database writes. Schedule results and advanced game logs: sportsdataverse.
"""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
import advanced_learning as A

EXTRA=['team_rating_gap','hierarchical_rating_gap','conference_strength_gap','opponent_rating_sos_gap','prior_year_rating_gap','short_half_life_rating_gap','home_rating_proxy']

def schedule(path):
 s=pd.read_csv(path,skipinitialspace=True)
 s=s[(s.home_division.eq('fbs')|s.away_division.eq('fbs'))].copy()
 s=s.dropna(subset=['game_id','home_id','away_id','start_date','week','neutral_site']).drop_duplicates('game_id')
 s['id']=s.game_id.astype(int).astype(str);s['h']=s.home_id.astype(int).astype(str);s['a']=s.away_id.astype(int).astype(str)
 s['week']=s.week.astype(int);s.loc[s.season_type.eq('postseason'),'week']=16
 s['t']=pd.to_datetime(s.start_date,utc=True,errors='raise').map(lambda t:int(t.timestamp()))
 s['status']=np.where(s.completed.astype(str).str.lower().eq('true')&s.home_points.notna()&s.away_points.notna()&s.home_points.ne(s.away_points),'post','pre')
 s['hs']=s.home_points;s['as']=s.away_points;s['neutral']=s.neutral_site.astype(bool)
 return s

def conferences(s):
 res={}
 for side in ['home','away']:
  for tid,conf,div in s[[side+'_id',side+'_conference',side+'_division']].itertuples(index=False,name=None):
   key=str(int(tid)); label=str(conf) if div=='fbs' and pd.notna(conf) else 'FCS/other'
   res[key]=label
 return res

def ratings(past,conf,week,half=12,team_penalty=2,conference_penalty=None):
 # Team effects and optional partial pooling by conference. Venue is fixed to 2.4 points.
 if past.empty:return {},{}
 ids=sorted(set(past.h)|set(past.a)); ix={k:i for i,k in enumerate(ids)}; cs=sorted({conf.get(t,'FCS/other') for t in ids}); ci={c:i for i,c in enumerate(cs)};n=len(ids); use=conference_penalty is not None
 x=np.zeros((len(past),n+len(cs)*use)); jj=np.arange(len(past)); ih=past.h.map(ix).to_numpy();ia=past.a.map(ix).to_numpy(); x[jj,ih]=1;x[jj,ia]=-1
 if use:
  ch=past.h.map(lambda t:ci[conf.get(t,'FCS/other')]).to_numpy();ca=past.a.map(lambda t:ci[conf.get(t,'FCS/other')]).to_numpy(); x[jj,n+ch]+=1;x[jj,n+ca]-=1
 w=2.**(-(week-past.week.to_numpy())/half);y=(past.hs-past['as']).to_numpy()-2.4*(~past.neutral).to_numpy();pen=np.r_[np.full(n,team_penalty),np.full(len(cs)*use,conference_penalty if use else 0)]
 co=np.linalg.solve(x.T@(x*w[:,None])+np.diag(pen),x.T@(y*w));c={k:float(co[n+i]) for k,i in ci.items()} if use else {};r={k:float(co[i]+c.get(conf.get(k,'FCS/other'),0)) for k,i in ix.items()};return r,c

def season(s,adv,prior):
 led=s[['id','week','h','a','hs','as','neutral','t','status']].to_numpy().tolist();g,d=A.load(led,adv); rows=A.build(g,d); conf=conferences(s); out=[]
 for w in sorted({r['week'] for r in rows}):
  cutoff=g[g.week.eq(w)].t.min(); past=s[(s.week<w)&(s.t+14400<cutoff)&s.status.eq('post')].copy()
  plain,_=ratings(past,conf,w,half=12,team_penalty=2);hier,cc=ratings(past,conf,w,half=12,team_penalty=4,conference_penalty=3);recent,_=ratings(past,conf,w,half=4,team_penalty=1.5,conference_penalty=3)
  opponents=pd.concat([past[['h','a']].rename(columns={'h':'team','a':'opp'}),past[['a','h']].rename(columns={'a':'team','h':'opp'})]);sos=opponents.assign(r=opponents.opp.map(hier)).groupby('team').r.mean().to_dict()
  def delta(v,h,a):return v.get(h,0.)-v.get(a,0.)
  for r in rows:
   if r['week']!=w:continue
   h,a=r['h'],r['a']; v=r['x'][5];c=cc.get(conf.get(h),0)-cc.get(conf.get(a),0)
   x=[delta(plain,h,a),delta(hier,h,a),c,delta(sos,h,a),delta(prior,h,a),delta(recent,h,a),delta(hier,h,a)+2.4*v]
   out.append({**r,'x':r['x']+x,'season':int(s.season.iloc[0]),'home_conference':conf.get(h),'away_conference':conf.get(a)})
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--data-dir',type=Path,default=Path('data'));p.add_argument('--output',type=Path,default=Path('challenger_features.json'));args=p.parse_args();rows=[]
 # First season is a cold start; its prior-year feature is deliberately zero.
 prior={}
 for y in range(2022,2027):
  s=schedule(args.data_dir/f'schedule_{y}.csv');adv=pd.read_parquet(args.data_dir/f'advanced_{y}.parquet');r=season(s,adv,prior);rows+=r
  print(y,len(r),sum(z['y'] is not None for z in r),flush=True)
  prior,_=ratings(s[s.status.eq('post')],conferences(s),17,half=12,team_penalty=4,conference_penalty=3)
 args.output.write_text(json.dumps(rows,allow_nan=False))
if __name__=='__main__':main()
