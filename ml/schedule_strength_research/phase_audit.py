"""Audit selected phase-specific model, feature families and training-window sensitivity.
2026 replay is descriptive; choose training windows and ablations on 2023–25 only.
"""
import argparse,json,warnings
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.exceptions import ConvergenceWarning
from phase_regularization import fitpred,grfit,FAMILIES
from diagnostic_tuning import matrix,learner,SETS,NAMES,old_predict,ci_delta,met,slope,err_stats,slices
from scipy.special import expit

def main():
 p=argparse.ArgumentParser();p.add_argument('--features',type=Path,default=Path('diagnostic_features.json'));p.add_argument('--phase-report',type=Path,default=Path('phase_regularization_report.json'));p.add_argument('--reference',type=Path,default=Path('data/current_replay_oriented.json'));p.add_argument('--output',type=Path,default=Path('phase_audit_report.json'));a=p.parse_args()
 raw=json.loads(a.features.read_text());rows=[r for r in raw if r['y'] is not None];X=matrix(rows);y=np.array([r['y'] for r in rows]);s=np.array([r['season'] for r in rows]);w=np.array([r['week'] for r in rows]);n=len(y);prev=json.loads(a.phase_report.read_text());early=prev['choices']['early'];late=prev['choices']['late'];assert early['weight']==late['weight']==1
 cs=[early['selected'],late['selected']];old=np.full(n,np.nan);phase=np.full(n,np.nan);folds=[]
 for yr in [2023,2024,2025,2026]:
  for week in sorted(set(w[s==yr])):
   tr=np.where((s<yr)|((s==yr)&(w<week)))[0];te=np.where((s==yr)&(w==week))[0];folds.append((yr,week,tr,te))
   old[te]=old_predict(rows,tr,te);phase[te]=fitpred(cs[int(week>=11)],X,y,s,tr,te)
 byid={r['id']:i for i,r in enumerate(rows)};ii=[];bb=[];ww=[]
 for r in json.loads(a.reference.read_text()):
  i=byid[str(r['game_id'])];z=rows[i];sign=1 if (z['h'],z['a'])==(str(r['home_id']),str(r['away_id'])) else -1 if r['neutral'] and (z['a'],z['h'])==(str(r['home_id']),str(r['away_id'])) else 0
  assert sign and z['y']==float(r['actual_margin'])*sign;ii.append(i);bb.append(float(r['ensemble_margin'])*sign);ww.append(r['week'])
 ii=np.array(ii);bb=np.array(bb);ww=np.array(ww);assert len(ii)==213
 yy=y[ii];oo=old[ii];pp=phase[ii];h=(s>=2023)&(s<=2025);ab=abs(oo);ac=abs(yy);d=abs(pp-yy)-abs(bb-yy)
 assert abs(np.mean(abs(pp-yy))-prev['results']['phase_specific']['matched']['mae'])<1e-9
 masks={'forecast_0_7':ab<7,'forecast_7_14':(ab>=7)&(ab<14),'forecast_14_21':(ab>=14)&(ab<21),'forecast_21_plus':ab>=21,'actual_0_7':ac<7,'actual_7_14':(ac>=7)&(ac<14),'actual_14_28':(ac>=14)&(ac<28),'actual_28_plus':ac>=28,'cross_conference':X[ii,37]>0,'conference_game':X[ii,37]==0}
 out={'phase_matched':met(yy,pp,slope(y[h],phase[h])),'prior_matched':met(yy,oo,slope(y[h],old[h])),'deployed_matched':met(yy,bb),'delta_vs_deployed':float(d.mean()),'week_block_ci95_vs_deployed':ci_delta(d,ww),'loss_prior':err_stats(yy,oo),'loss_phase':err_stats(yy,pp),'loss_deployed':err_stats(yy,bb),'slices':slices(yy,pp,masks,oo),'learning_windows':[],'ablations':[]}
 # Training window sensitivity (only historical late weeks select). Includes 2022 with cold started priors.
 opts=[]
 for k in [1,2,3,4]:
  pred=np.full(n,np.nan);tlist=[]
  for yr,week,tr,te in folds:
   if week<11:continue
   tr=tr[s[tr]>=yr-k];pred[te]=fitpred(cs[1],X,y,s,tr,te);tlist.append(len(tr))
  mh=h&(w>=11);q=(s==2026)&(w>=11);v={'previous_seasons':k,'historical_late_mae':float(np.mean(abs(pred[mh]-y[mh]))),'matched_2026_mae':float(np.mean(abs(pred[ii]-yy))),'mean_train_games':float(np.mean(tlist))};out['learning_windows'].append(v);opts.append((v['historical_late_mae'],k,pred))
 k=min(opts,key=lambda z:z[0])[1];out['historical_selected_window']=k
 # Leave each input family out, keeping fixed late-model parameters and fitting in each historical fold.
 base=cs[1];orig=SETS[base['group']]
 for family,ix in FAMILIES.items():
  keep=[i for i in orig if i not in ix];removed=[NAMES[i] for i in orig if i in ix]
  if not removed or len(keep)<2:continue
  g='drop_'+family;SETS[g]=keep;c={**base,'group':g};pred=np.full(n,np.nan)
  for yr,week,tr,te in folds:
   if week<11:continue
   pred[te]=fitpred(c,X,y,s,tr,te)
  mh=h&(w>=11);out['ablations'].append({'removed_family':family,'n_removed':len(removed),'features':removed,'historical_late_mae':float(np.mean(abs(pred[mh]-y[mh]))),'historical_delta':float(np.mean(abs(pred[mh]-y[mh])-abs(phase[mh]-y[mh]))),'matched_2026_mae':float(np.mean(abs(pred[ii]-yy)))})
 # Block-bootstrap variance proxy for chosen late model at week 11 freeze.
 tr=np.where((s<2026)|((s==2026)&(w<min(ww))))[0];groups=np.unique(s[tr]*100+w[tr]);blocks=[tr[s[tr]*100+w[tr]==g] for g in groups];rng=np.random.default_rng(17);draws=rng.integers(0,len(blocks),(60,len(blocks)));ps=[];coeff=[]
 for draw in draws:
  idx=np.concatenate([blocks[k] for k in draw]);co,ix=learner(base,X[idx],y[idx],s[idx]);ps.append(X[ii][:,ix]@co);coeff.append(co)
 sd=np.std(ps,axis=0,ddof=1);out['bootstrap_phase_late']={'mean_prediction_sd':float(sd.mean()),'median_prediction_sd':float(np.median(sd)),'p90_prediction_sd':float(np.quantile(sd,.9))}
 # Actual fitted coefficients at pre-bowl snapshot; use standardized effect magnitude, not causal importance.
 train=np.where((s<2026)|((s==2026)&(w<16)))[0];coef,ix=learner(base,X[train],y[train],s[train]);rms=np.sqrt(np.mean(X[train][:,ix]**2,axis=0));out['late_coefficients']=[{'feature':NAMES[i],'coefficient':float(c),'rms_effect_points':float(c*r),'bootstrap_sign_agreement':float(np.mean(np.sign(np.array(coeff)[:,j])==np.sign(c)))} for j,(i,c,r) in enumerate(zip(ix,coef,rms))]
 # Verify chosen elastic-net fits converge in each historic forecast step.
 with warnings.catch_warnings(record=True) as caught:
  warnings.simplefilter('always',ConvergenceWarning)
  for yr,week,tr,te in folds:
   if week>=11:fitpred(base,X,y,s,tr,te)
  out['selected_late_convergence_warnings']=sum(issubclass(v.category,ConvergenceWarning) for v in caught)
 # Save paired outputs for audit and reproducibility (public sports outcomes and predictions).
 out['forecast_pairs']=[{'game_id':rows[i]['id'],'week':int(wk),'actual_home_margin':float(v),'deployed':float(b),'prior_challenger':float(o),'phase_challenger':float(q)} for i,wk,v,b,o,q in zip(ii,ww,yy,bb,oo,pp)]
 out['notes']=['The 2026 replay is not a fresh holdout. Ablations and training-window differences are diagnostic, not a new promoted model.','Bootstrap uses season/week blocks and freezes predictors at week 11; it measures fitting instability, not game randomness.','Coefficients may remain correlated. Selection folds are conditional on previous feature research.']
 a.output.write_text(json.dumps(out,indent=2,allow_nan=False));print('AUDIT',out['phase_matched'],out['week_block_ci95_vs_deployed'],out['historical_selected_window'],out['bootstrap_phase_late'])
if __name__=='__main__':main()
