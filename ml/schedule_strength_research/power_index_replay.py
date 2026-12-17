"""Reproduce the archived season_engine.rank_teams points-scale rating.
Uses exact score-side formulation (35-point cap, FCS fixed -16, 2.4 home
field, shrinking ridge prior); historical preseason ratings unavailable,
so the preseason prior is zero. Conference membership is from each schedule.
This is a historical reconstruction, not an archive of issued forecasts.
"""
import json,argparse
from pathlib import Path
import numpy as np,pandas as pd
from build_challenger import schedule

def power(past,teams):
 ids=sorted(teams);ix={k:i for i,k in enumerate(ids)};n=len(ids);x=np.zeros((len(past),n));fixed=np.zeros(len(past));cnt=np.zeros(n)
 for j,r in enumerate(past.itertuples()):
  for t,sign in [(r.h,1),(r.a,-1)]:
   if t in ix:x[j,ix[t]]+=sign;cnt[ix[t]]+=1
   else:fixed[j]+=-16.*sign
 p=5/(1+cnt/2)**2;hfa=2.4*(~past.neutral).to_numpy();y=np.clip((past.hs-past['as']).to_numpy()-hfa,-35,35)-fixed
 co=np.linalg.solve(x.T@x+np.diag(p+.005),x.T@y);co=np.clip(co,-35,35).round(2);return dict(zip(ids,co))

def append(rows,data_dir):
 for y in range(2022,2027):
  s=schedule(data_dir/f'schedule_{y}.csv');teams=set(s.loc[s.home_division.eq('fbs'),'h'])|set(s.loc[s.away_division.eq('fbs'),'a']);rr=[r for r in rows if r['season']==y]
  for w in sorted({r['week'] for r in rr}):
   cutoff=s[s.week.eq(w)].t.min();past=s[(s.week<w)&(s.t+14400<cutoff)&s.status.eq('post')];p=power(past,teams)
   for r in rr:
    if r['week']==w:
     m=round(float(p.get(r['h'],-16)-p.get(r['a'],-16)+2.4*r['x'][5]),1);r['x']=r['x'][:28]+[m]
 return rows
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--features',type=Path,default=Path('challenger_features.json'));a.add_argument('--data-dir',type=Path,default=Path('data'));a.add_argument('--output',type=Path,default=Path('challenger_features_pi.json'));a=a.parse_args();r=append(json.loads(a.features.read_text()),a.data_dir);a.output.write_text(json.dumps(r,allow_nan=False));print(next(x for x in r if x['id']=='401874297'))
