"""Predefined phase-specific and grouped regularization experiments.
All model/weight choices use 2023–25 chronological predictions; 2026 replay is descriptive.
"""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.special import expit
from diagnostic_tuning import matrix,learner,SETS,NAMES,old_predict,ci_delta,met,slope

# Partition signed feature columns into correlated families. Different group penalties
# control effective family influence rather than treating correlated duplicates as extra votes.
FAMILIES={
 'score':{0,1,2,3,4,39},'venue':{5},
 'epa':set(range(6,21))|{40},
 'rating':{21,22,23,24,25,26,28,29,30,31,41,42,43},
 'scoring_adjusted':{32,33,34,35},
 'interaction':{44,45,46,47}
}
def grfit(c,X,y,season):
 ix=SETS[c['group']];z=X[:,ix];w=np.ones(len(y))
 if c.get('recency'):w=2.**(-(max(season)-season)/c['recency'])
 w=w/w.sum();scale=np.sqrt(np.maximum(np.average(z*z,axis=0,weights=w),1e-12));z=z/scale
 # Each family scaled by effective column count or manually specified multiplier.
 fam=[next((f for f,vals in FAMILIES.items() if i in vals),'venue') for i in ix];pen=np.array([c['alpha']*c['multipliers'].get(f,1.)*(fam.count(f) if c.get('size_penalty') else 1) for f in fam])
 a=z.T@(z*w[:,None])+np.diag(pen);b=z.T@(w*y);co=np.linalg.solve(a,b)
 if c.get('loss')=='huber':
  for _ in range(10):
   rr=y-z@co;rw=w*np.minimum(1.,12/np.maximum(abs(rr),1e-9));new=np.linalg.solve(z.T@(z*rw[:,None])+np.diag(pen),z.T@(rw*y))
   if np.linalg.norm(new-co)<1e-5:co=new;break
   co=new
 return co/scale,ix
def grid():
 out=[]
 for g in ['augmented_full','hybrid','rating_compact','robust_compact','robust_prior']:
  for a in [.005,.03,.10]:
   for mp,label in [({'rating':.4,'score':2.,'epa':3.,'interaction':2.},'rating_focus'),({'rating':1.,'score':1.,'epa':1.,'interaction':3.},'all_balanced'),({'rating':1.,'score':2.,'epa':3.,'interaction':3.,'venue':.3},'family_shrink')]:
    out.append(dict(name=f'{g}_{label}_{a}',group=g,kind='group',alpha=a,multipliers=mp,size_penalty=True))
    if a!=.1:out.append(dict(name=f'{g}_{label}_huber_{a}',group=g,kind='group',alpha=a,multipliers=mp,size_penalty=True,loss='huber'))
 # Include selected prior stage alternatives (all chosen before evaluating 2026 in that stage).
 return out
def fitpred(c,X,y,s,tr,te):
 co,ix=grfit(c,X[tr],y[tr],s[tr]) if c['kind']=='group' else learner(c,X[tr],y[tr],s[tr]);return X[te][:,ix]@co
def main():
 p=argparse.ArgumentParser();p.add_argument('--features',type=Path,default=Path('diagnostic_features.json'));p.add_argument('--prior-report',type=Path,default=Path('diagnostic_report.json'));p.add_argument('--reference',type=Path,default=Path('data/current_replay_oriented.json'));p.add_argument('--output',type=Path,default=Path('phase_regularization_report.json'));a=p.parse_args()
 raw=json.loads(a.features.read_text());rows=[r for r in raw if r['y'] is not None];X=matrix(rows);y=np.array([r['y'] for r in rows]);s=np.array([r['season'] for r in rows]);w=np.array([r['week'] for r in rows]);n=len(y);prev=json.loads(a.prior_report.read_text())
 cfgs=grid();# Add one historical tuning best per predefined feature family/algorithm from stage 1 only.
 for g in SETS:
  opts=[c for c in prev['all_tuning'] if c['group']==g]
  if g in ['rating_full','rating_dedup','rating_min','rating_compact','rating_single','original_full','feature_compact','robust_min','robust_compact','robust_prior','hybrid','augmented_full'] and opts:cfgs.append(opts[0])
 for kind in ['elastic','pcr','smooth_mae','huber']:
  opts=[c for c in prev['all_tuning'] if c['kind']==kind]
  if opts:cfgs.append(opts[0])
 cfgs=list({c['name']:c for c in cfgs}.values())
 folds=[]
 for year in [2023,2024,2025,2026]:
  for week in sorted(set(w[s==year])):
   tr=np.where((s<year)|((s==year)&(w<week)))[0];te=np.where((s==year)&(w==week))[0];folds.append((year,week,tr,te))
 old=np.full(n,np.nan)
 for year,week,tr,te in folds:old[te]=old_predict(rows,tr,te)
 preds={};tmask=(s>=2023)&(s<=2025);early=w<11;late=~early
 for c in cfgs:
  q=np.full(n,np.nan)
  for year,week,tr,te in folds:
   if year==2026:break
   q[te]=fitpred(c,X,y,s,tr,te)
  preds[c['name']]=q
  print('FIT',c['name'],round(np.mean(abs(q[tmask&late]-y[tmask&late])),4),flush=True)
 def select(mask):
  options=[(float(np.mean(abs(old[mask]-y[mask]))),None,0.)]
  for c in cfgs:
   for wgt in [.25,.5,.75,1.]:
    q=old[mask]*(1-wgt)+wgt*preds[c['name']][mask];options.append((float(np.mean(abs(q-y[mask]))),c,wgt))
  return min(options,key=lambda v:v[0])
 def pred_choice(c,wgt,mask):
  return old[mask] if c is None else old[mask]*(1-wgt)+wgt*preds[c['name']][mask]
 nested={}
 for yr in [2024,2025]:
  mm=(s>=2023)&(s<yr);ev=s==yr;nested[str(yr)]={}
  for group,phase in [('early',early),('late',late),('all',np.ones(n,bool))]:
   val,c,b=select(mm&phase);m=ev&phase;pred=pred_choice(c,b,m)
   nested[str(yr)][group]={'config':c['name'] if c else 'prior_challenger','weight':b,'mae':float(np.mean(abs(pred-y[m]))),'prior':float(np.mean(abs(old[m]-y[m]))),'n':int(sum(m))}
 choices={key:select(tmask&mask) for key,mask in [('early',early),('late',late),('all',np.ones(n,bool))]}
 print('CHOICES',[(k,v[1]['name'] if v[1] else 'prior_challenger',v[2],v[0]) for k,v in choices.items()],flush=True)
 for _,c,_ in choices.values():
  if c is None:continue
  for yr,week,tr,te in folds:
   if yr==2026:preds[c['name']][te]=fitpred(c,X,y,s,tr,te)
 # Phase-specific design is determined ex ante by week number, not actual score.
 phasep=old.copy()
 for key,mask in [('early',early),('late',late)]:
  _,c,weight=choices[key];phasep[mask]=pred_choice(c,weight,mask)
 _,c,weight=choices['all'];allp=old.copy() if c is None else old*(1-weight)+weight*preds[c['name']]
 byid={r['id']:i for i,r in enumerate(rows)};ii=[];bb=[];ww=[]
 for r in json.loads(a.reference.read_text()):
  i=byid[str(r['game_id'])];z=rows[i];sign=1 if (z['h'],z['a'])==(str(r['home_id']),str(r['away_id'])) else -1 if r['neutral'] and (z['a'],z['h'])==(str(r['home_id']),str(r['away_id'])) else 0
  assert sign and z['y']==float(r['actual_margin'])*sign;ii.append(i);bb.append(float(r['ensemble_margin'])*sign);ww.append(r['week'])
 ii=np.array(ii);ww=np.array(ww);bb=np.array(bb);assert len(ii)==213
 out={'n_configs':len(cfgs),'choices':{key:{'selected':c,'weight':weight,'historical_tune_mae':mae,'historical_n':int(sum(tmask&({'early':early,'late':late,'all':np.ones(n,bool)}[key])))} for key,(mae,c,weight) in choices.items()},'nested':nested,'results':{},'forecasts':[]}
 for key,q in [('prior',old),('phase_specific',phasep),('all_season',allp)]:
  k=slope(y[tmask],q[tmask]);d=abs(q[ii]-y[ii])-abs(old[ii]-y[ii])
  out['results'][key]={'tune_all':met(y[tmask],q[tmask],k),'tune_late':met(y[tmask&late],q[tmask&late],k),'all_2026':met(y[s==2026],q[s==2026],k),'matched':{**met(y[ii],q[ii],k),'delta_vs_prior':float(np.mean(d)),'week_block_ci95':ci_delta(d,ww)}}
 out['results']['deployed_matched']=met(y[ii],bb)
 # Learning curve of frozen historical-selected late candidate on matched replay: progressively more
 # previous seasons (plus same-year prior weeks), evaluated on the same games, not used to select.
 c=choices['late'][1];c=choices['all'][1] if c is None else c;out['learning_curve']=[]
 if c:
  for yrs in [1,2,3,4]:
   pred=np.full(n,np.nan);train_sizes=[]
   for yr,week,tr,te in folds:
    if yr!=2026:continue
    tr=tr[s[tr]>=2026-yrs];pred[te]=fitpred(c,X,y,s,tr,te);train_sizes.append(len(tr))
   out['learning_curve'].append({'previous_seasons':yrs,'mean_training_games':float(np.mean(train_sizes)),'matched_mae':float(np.mean(abs(pred[ii]-y[ii]))),'all_2026_mae':float(np.mean(abs(pred[s==2026]-y[s==2026])))})
 # Generate phase model future forecasts, same-week outcomes excluded.
 future=[r for r in raw if r['season']==2026 and r['y'] is None]
 for week in sorted({r['week'] for r in future}):
  fr=[r for r in future if r['week']==week];ar=rows+fr;XX=matrix(ar);ss=np.r_[s,np.full(len(fr),2026)];yy=np.r_[y,np.full(len(fr),np.nan)];tr=np.where((s<2026)|((s==2026)&(w<week)))[0];te=np.arange(n,n+len(fr));prior=old_predict(ar,tr,te)
  _,c,b=choices['early' if week<11 else 'late'];q=prior if c is None else (1-b)*prior+b*fitpred(c,XX,yy,ss,tr,te)
  k=slope(y[tmask],phasep[tmask])
  for r,o,v in zip(fr,prior,q):out['forecasts'].append({'id':r['id'],'home':r['h'],'away':r['a'],'prior':float(o),'phase':float(v),'probability':float(expit(v*k))})
 out['notes']=['Late phase predeclared weeks >=11; only 2023–25 select weights/configurations. 2026 previously examined; this is retrospective, NOT independent confirmation.','Nested historical results conditional on stage-1 feature and candidate design; older reference weights were selected on 2024–25.','Learning curve is descriptive and does not tune train-history length on 2026.','No changes to production.']
 a.output.write_text(json.dumps(out,indent=2,allow_nan=False));print('DONE',out['results'],flush=True)
if __name__=='__main__':main()
