"""Research-only, pre-week feature augmentation. Uses score results as-of cutoff."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from build_challenger import schedule,conferences

EXTRA_NAMES=['robust capped rating','prior-shrunk rating','prior-shrunk recent rating','adjusted scoring offense gap','adjusted scoring defense gap','opponent-adjusted recent residual','rest-day gap','minimum previous games','cross-conference','postseason']
def design(past,conf):
 ids=sorted(set(past.h)|set(past.a));ix={k:i for i,k in enumerate(ids)};n=len(ids);cs=sorted({conf.get(t,'FCS/other') for t in ids});ci={c:i for i,c in enumerate(cs)}
 h=past.h.map(ix).to_numpy();a=past.a.map(ix).to_numpy();ch=np.array([ci[conf.get(t,'FCS/other')] for t in past.h]);ca=np.array([ci[conf.get(t,'FCS/other')] for t in past.a]);j=np.arange(len(past));X=np.zeros((len(past),n+len(cs)));X[j,h]+=1;X[j,a]-=1;X[j,n+ch]+=1;X[j,n+ca]-=1
 return ids,ix,cs,ci,h,a,X
def robust(past,conf,week,prior=None,half=12,pen=3.,confpen=3.,shrink=.65,cap=35.,delta=17.):
 ids,ix,cs,ci,h,a,X=design(past,conf);n=len(ids)
 w=2.**(-(week-past.week.to_numpy())/half)
 y=np.clip((past.hs-past['as']).to_numpy()-2.4*(~past.neutral).to_numpy(),-cap,cap)
 mu=np.zeros(n+len(cs));pr=np.r_[np.full(n,pen),np.full(len(cs),confpen)]
 if prior:
  for c,i in ci.items():
   vals=[prior[t] for t in ids if conf.get(t,'FCS/other')==c and t in prior]
   mu[n+i]=shrink*(float(np.mean(vals)) if vals else 0.)
  for t,i in ix.items():
   if t in prior:mu[i]=shrink*prior[t]-mu[n+ci[conf.get(t,'FCS/other')]]
 ww=w
 for _ in range(4):
  beta=np.linalg.solve(X.T@(ww[:,None]*X)+np.diag(pr),X.T@(ww*y)+pr*mu)
  rr=y-X@beta;ww=w*np.minimum(1.,delta/np.maximum(abs(rr),1e-6))
 return dict(zip(ids,[float(beta[i]+beta[n+ci[conf.get(t,'FCS/other')]]) for i,t in enumerate(ids)]))
def scoring(past,conf,week):
 ids,ix,cs,ci,h,a,X=design(past,conf);n=len(ids);j=np.arange(2*len(past));off=np.r_[h,a];defn=np.r_[a,h]
 A=np.zeros((len(j),2*n));A[j,off]=1;A[j,n+defn]=1
 y=np.r_[past.hs.to_numpy()-1.2*(~past.neutral).to_numpy(),past['as'].to_numpy()+1.2*(~past.neutral).to_numpy()]
 w=np.tile(2.**(-(week-past.week.to_numpy())/8),2);ym=np.average(y,weights=w);b=np.linalg.solve(A.T@(w[:,None]*A)+np.eye(2*n)*3.,A.T@(w*(np.clip(y,0,55)-ym)))
 return {t:float(b[i]) for i,t in enumerate(ids)},{t:float(-b[n+i]) for i,t in enumerate(ids)}
def augment(rows,dd):
 prior={}
 for year in sorted({r['season'] for r in rows}):
  s=schedule(dd/f'schedule_{year}.csv');conf=conferences(s);rows_y=[r for r in rows if r['season']==year]
  for week in sorted({r['week'] for r in rows_y}):
   cutoff=s[s.week.eq(week)].t.min();past=s[(s.week<week)&(s.t+14400<cutoff)&s.status.eq('post')]
   if past.empty:raise ValueError((year,week))
   rating=robust(past,conf,week);pr=robust(past,conf,week,prior,pen=3.,confpen=3.);recent=robust(past,conf,week,prior,half=4.,pen=1.5,confpen=3.);off,de=scoring(past,conf,week)
   a=past[['h','a','hs','as','t','neutral']].copy();a.columns=['team','opp','pf','pa','t','neutral'];a['v']=~a.neutral
   b=past[['a','h','as','hs','t','neutral']].copy();b.columns=['team','opp','pf','pa','t','neutral'];b['v']=-(~b.neutral).astype(int)
   rr=pd.concat([a,b]).sort_values('t');rr['res']=rr.pf-rr.pa-2.4*rr.v.astype(float)-rr.team.map(pr)+rr.opp.map(pr)
   state=rr.groupby('team').agg(n=('t','size'),last=('t','max'));res=rr.groupby('team').res.apply(lambda x:x.tail(3).mean()).to_dict()
   for r in rows_y:
    if r['week']!=week:continue
    h,a=r['h'],r['a'];g=lambda d:d.get(h,0.)-d.get(a,0.)
    n=min(int(state.loc[h,'n']),int(state.loc[a,'n']));rest=np.clip((state.loc[a,'last']-state.loc[h,'last'])/86400,-21,21)
    r['x']=r['x'][:29]+[g(rating),g(pr),g(recent),g(off),g(de),g(res),float(rest),float(n),float(conf.get(h)!=conf.get(a)),float(week==16)]
  prior=robust(s[s.status.eq('post')],conf,17)
  print('AUGMENT',year,len(rows_y),flush=True)
 return rows
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--features',type=Path,default=Path('challenger_features_pi.json'));ap.add_argument('--data-dir',type=Path,default=Path('data'));ap.add_argument('--output',type=Path,default=Path('diagnostic_features.json'));a=ap.parse_args();a.output.write_text(json.dumps(augment(json.loads(a.features.read_text()),a.data_dir),allow_nan=False))
