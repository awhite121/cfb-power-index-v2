"""Chronological diagnostic audit of CFB challenger. No production writes.
Hyperparameters chosen solely from 2023–25 rolling-season predictions.
Prior 2026 evaluations mean this replay is NOT an untouched test.
"""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.linear_model import ElasticNet, HuberRegressor
from tune_challenger import fit,metrics,slope,GROUPS
from advanced_learning import NAMES
from build_challenger import EXTRA
from diagnostic_features import EXTRA_NAMES

NAMES=NAMES+EXTRA+['original Power Index']+EXTRA_NAMES
# Extra transparent contrasts and signed interactions; unsigned metadata only modulates signed features.
MORE=['scoring margin gap','net adjusted EPA','rating recency change','hierarchy increment','prior-adjusted rating recency','early prior interaction','cross-conference rating interaction','early season rating interaction','postseason rating interaction']
NAMES+=MORE
def matrix(rows):
 x=np.array([r['x'] for r in rows],float);n=x[:,36];cross=x[:,37];post=x[:,38];early=np.maximum(0.,1-n/10.)
 return np.column_stack([x,x[:,0]+x[:,1],x[:,6]+x[:,7],x[:,26]-x[:,22],x[:,22]-x[:,21],x[:,31]-x[:,30],x[:,25]*early,x[:,22]*cross,x[:,30]*early,x[:,30]*post])
SETS={
 'rating_full':[5,21,22,23,24,25,26,27,28],
 'rating_dedup':[5,21,22,23,24,25,26,28],
 'rating_min':[5,22,25,41],
 'rating_compact':[5,22,23,24,25,41,39],
 'rating_single':[5,22],
 'original_full':[i for i in range(29) if i!=27],
 'feature_compact':[5,22,23,24,25,39,40,41,8,9,18,19,20],
 'robust_min':[5,29,30,43],
 'robust_compact':[5,29,30,31,32,33,34,35,39,40],
 'robust_prior':[5,30,31,25,43,44,45,46,47],
 'hybrid':[5,22,23,24,25,29,30,31,32,33,34,35,39,40,43,44,45,46,47],
 'augmented_full':[i for i in range(36) if i!=27]+list(range(39,48)),
}
def candidate_configs():
 c=[]
 for g in SETS:
  for a in [.0001,.003,.03,.15]:c.append(dict(name=f'{g}_ridge_{a}',group=g,kind='ridge',alpha=a))
  for a in [.001,.02]:c.append(dict(name=f'{g}_mae_{a}',group=g,kind='smooth_mae',alpha=a))
 for g in ['rating_dedup','feature_compact','robust_compact','robust_prior','hybrid','augmented_full']:
  for a in [.001,.02]:c.append(dict(name=f'{g}_huber_{a}',group=g,kind='huber',alpha=a))
  for a in [.005,.05]:c.append(dict(name=f'{g}_elastic_{a}',group=g,kind='elastic',alpha=a))
 for g in ['original_full','augmented_full','rating_dedup','hybrid']:
  for k in [3,5,8,12]:
   if k>=len(SETS[g]):continue
   c.append(dict(name=f'{g}_pcr_{k}',group=g,kind='pcr',alpha=.003,k=k))
 for g in ['robust_compact','robust_prior','hybrid','rating_compact']:
  for a in [.003,.03]:
   c.append(dict(name=f'{g}_weighted_ridge_{a}',group=g,kind='ridge',alpha=a,half=1.5))
 # Fixed less-shrunk vs heavily shrink ridge provides a train/validation curve.
 return c

def learner(c,X,y,season):
 ix=SETS[c['group']];x=X[:,ix];w=np.ones(len(y))
 if 'half' in c:w=2.**(-(max(season)-season)/c['half'])
 w=w/w.sum();scale=np.sqrt(np.maximum(np.average(x*x,axis=0,weights=w),1e-12));z=x/scale;reg=c['alpha'];proj=None
 kind=c['kind']
 if kind=='pcr':
  _,_,vt=np.linalg.svd(np.sqrt(w)[:,None]*z,full_matrices=False);proj=vt[:c['k']].T;z=z@proj
 h=z.T@(z*w[:,None]);b=z.T@(w*y);p=z.shape[1];beta=np.linalg.solve(h+np.eye(p)*reg,b)
 if kind=='smooth_mae':
  # Pseudo-Huber / smooth absolute error tolerance 1 point, weighted mean loss.
  def fg(q):
   res=z@q-y;root=np.sqrt(1+res*res)
   return np.dot(w,root-1)+reg*np.dot(q,q),z.T@(w*res/root)+2*reg*q
  beta=minimize(fg,beta,method='L-BFGS-B',jac=True,options={'maxiter':100,'ftol':1e-9}).x
 elif kind=='huber':
  # IRLS Huber: threshold 10 points, robust against large residuals.
  for _ in range(12):
   r=y-z@beta;rw=w*np.minimum(1.,10/np.maximum(abs(r),1e-9));new=np.linalg.solve(z.T@(rw[:,None]*z)+np.eye(p)*reg,z.T@(rw*y))
   if np.linalg.norm(new-beta)<1e-5:beta=new;break
   beta=new
 elif kind=='elastic':
  m=ElasticNet(alpha=reg,l1_ratio=.75,fit_intercept=False,max_iter=3000,tol=1e-5).fit(z,y,sample_weight=w);beta=m.coef_
 coef=(proj@beta if proj is not None else beta)/scale
 return coef,ix

def predict(c,X,y,season,tr,te):
 coef,ix=learner(c,X[tr],y[tr],season[tr]);return X[te][:,ix]@coef

def old_predict(rows,tr,te):
 a=[rows[i] for i in tr];b=[rows[i] for i in te]
 cs=[dict(group='score',kind='ridge',alpha=.01),dict(group='score_rating',kind='ridge',alpha=.0001),dict(group='rating',kind='huber',epsilon=1.15,alpha=.001)]
 return np.column_stack([fit(a,b,c) for c in cs])@np.array([.19,.19,.57])+.05*np.array([rows[i]['x'][28] for i in te])

def met(y,p,k=None):return metrics(y,p,k)
def ci_delta(delta,weeks,seed=42):
 rng=np.random.default_rng(seed);u=np.unique(weeks);ids=rng.integers(0,len(u),(5000,len(u)));d=np.array([delta[weeks==v].sum() for v in u]);n=np.array([sum(weeks==v) for v in u]);return np.quantile(d[ids].sum(axis=1)/n[ids].sum(axis=1),[.025,.975]).tolist()
def err_stats(y,p):
 d=p-y;e=abs(d);n=len(y);order=np.argsort(e);top=order[-max(1,int(np.ceil(n*.1))):];fav=np.sign(p)
 return {'n':n,'mae':float(e.mean()),'rmse':float(np.sqrt(np.mean(d*d))),'median_absolute_error':float(np.median(e)),'p90_absolute_error':float(np.quantile(e,.9)),'bias':float(d.mean()),'favorite_bias':float(np.mean(fav*d)),'pct_over_14':float(np.mean(e>14)),'pct_over_21':float(np.mean(e>21)),'top_decile_mae_loss_share':float(e[top].sum()/e.sum()),'top_decile_squared_loss_share':float(np.square(e[top]).sum()/np.square(e).sum())}
def slices(y,p,mask,old):
 out={}
 for key,m in mask.items():
  if np.sum(m)<3:continue
  e=np.abs(p[m]-y[m]);oe=np.abs(old[m]-y[m]);out[key]={**err_stats(y[m],p[m]),'old_mae':float(oe.mean()),'delta':float((e-oe).mean()),'share_of_mae_loss':float(e.sum()/abs(p-y).sum())}
 return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--features',type=Path,default=Path('diagnostic_features.json'));ap.add_argument('--reference',type=Path,default=Path('data/current_replay_oriented.json'));ap.add_argument('--output',type=Path,default=Path('diagnostic_report.json'));a=ap.parse_args()
 rows=[r for r in json.loads(a.features.read_text()) if r['y'] is not None];X=matrix(rows);y=np.array([r['y'] for r in rows]);s=np.array([r['season'] for r in rows]);w=np.array([r['week'] for r in rows]);n=len(y);print('DATA',n,X.shape,flush=True)
 # Multicollinearity only on past seasons. VIF from auxiliary regression; exact duplicates are explicit.
 z=X[s<2026,:29];zs=(z-z.mean(0))/np.maximum(z.std(0),1e-12);corr=np.corrcoef(z.T)
 pairs=sorted([(i,j) for i in range(29) for j in range(i)],key=lambda ij:-abs(corr[ij]))[:20]
 vif={}
 for i in range(29):
  xx=np.delete(zs,i,axis=1);v=zs[:,i];b=np.linalg.lstsq(xx,v,rcond=None)[0];res=v-xx@b;r2=1-np.dot(res,res)/np.dot(v,v);vif[NAMES[i]]=None if 1-r2<1e-10 else float(1/(1-r2))
 condition=lambda xx:float(np.linalg.cond(xx))
 dedup=[i for i in range(29) if i!=27]
 col={'n':int(len(z)),'features':29,'rank':int(np.linalg.matrix_rank(zs)),'condition_full':condition(zs),'condition_dedup':condition(zs[:,dedup]),'vif':vif,'corr_pairs':[{'a':NAMES[i],'b':NAMES[j],'r':float(corr[i,j])} for i,j in pairs],'exact_identity':'home_rating_proxy = hierarchical_rating_gap + 2.4 * home_venue','identity_error':float(np.max(abs(z[:,27]-z[:,22]-2.4*z[:,5])))}
 folds=[]
 for season in [2023,2024,2025,2026]:
  for week in sorted(set(w[s==season])):
   tr=np.where((s<season)|((s==season)&(w<week)))[0];te=np.where((s==season)&(w==week))[0];folds.append((season,week,tr,te))
 tune=s>=2023;old=np.full(n,np.nan)
 for season,week,tr,te in folds:old[te]=old_predict(rows,tr,te)
 cs=candidate_configs();res=[];preds={}
 for c in cs:
  p=np.full(n,np.nan);train_mae=[]
  for season,week,tr,te in folds:
   if season>2025:break
   coef,ix=learner(c,X[tr],y[tr],s[tr]);p[te]=X[te][:,ix]@coef
   train_mae.append((float(np.mean(abs(X[tr][:,ix]@coef-y[tr]))),len(te)))
  masks=[s==v for v in [2023,2024,2025]]
  score={str(v):float(np.mean(abs(p[m]-y[m]))) for v,m in zip([2023,2024,2025],masks)}
  score['pooled']=float(np.mean(abs(p[(s>=2023)&(s<=2025)]-y[(s>=2023)&(s<=2025)])))
  score['training']=float(np.average([x[0] for x in train_mae],weights=[x[1] for x in train_mae]))
  res.append({**c,'feature_count':len(SETS[c['group']]),'score':score});preds[c['name']]=p
  print('TUNE',c['name'],round(score['pooled'],4),flush=True)
 res.sort(key=lambda c:c['score']['pooled']);tmask=(s>=2023)&(s<=2025)
 # Fixed baseline and a convex mixture: tune candidate and weight only on historical OOF (incl. previous model).
 # In each nested historical fold, reselect weight based on earlier seasons only.
 def select(msk,blend=True):
  scores=[]
  for c in res:
   p=preds[c['name']];weights=[.25,.5,.75,1.] if blend else [1.]
   for weight in weights:
    q=old[msk]*(1-weight)+weight*p[msk]
    scores.append((float(np.mean(abs(y[msk]-q))),c,weight))
  scores.append((float(np.mean(abs(y[msk]-old[msk]))),None,0.))
  return min(scores,key=lambda v:v[0])
 nested={}
 for year in [2024,2025]:
  m=(s>=2023)&(s<year);q=s==year;v,c,weight=select(m);p=old[q] if c is None else old[q]*(1-weight)+weight*preds[c['name']][q]
  nested[str(year)]={'selected':c['name'] if c else 'prior_challenger','weight':weight,'mae':float(np.mean(abs(y[q]-p))),'old_mae':float(np.mean(abs(y[q]-old[q])))}
 v,chosen,weight=select(tmask);best=res[0];print('SELECTED',chosen['name'] if chosen else 'prior_challenger',weight,'best single',best['name'],flush=True)
 # 2026 evaluated only after selection. Evaluate a few predefined diagnostic candidates too.
 eval_cs={c['name']:c for c in [best,*([chosen] if chosen else []),next(c for c in res if c['group']=='rating_dedup'),next(c for c in res if c['group']=='rating_single'),next(c for c in res if c['group']=='robust_min'),next(c for c in res if c['group']=='original_full'),next(c for c in res if c['kind']=='elastic'),next(c for c in res if c['kind']=='pcr')]}
 for c in eval_cs.values():
  p=preds[c['name']]
  for sy,week,tr,te in folds:
   if sy==2026:p[te]=predict(c,X,y,s,tr,te)
 selected=old.copy() if chosen is None else old*(1-weight)+weight*preds[chosen['name']]
 ref=json.loads(a.reference.read_text());byid={r['id']:i for i,r in enumerate(rows)};ii=[];b=[];ww=[]
 for r in ref:
  i=byid[str(r['game_id'])];z=rows[i];sign=1 if (z['h'],z['a'])==(str(r['home_id']),str(r['away_id'])) else -1 if r['neutral'] and (z['a'],z['h'])==(str(r['home_id']),str(r['away_id'])) else 0
  assert sign and z['y']==float(r['actual_margin'])*sign
  ii.append(i);b.append(float(r['ensemble_margin'])*sign);ww.append(r['week'])
 ii=np.array(ii);b=np.array(b);ww=np.array(ww);assert len(ii)==213
 report={'n':n,'counts':{str(v):int(sum(s==v)) for v in sorted(set(s))},'config_count':len(res),'selection_weight_grid':[0,.25,.5,.75,1.],'multicollinearity':col,'top_tuning':res[:20],'all_tuning':res,'selected':chosen,'selected_weight':weight,'nested_historical':nested,'tune_selected_mae':v,'prior_tune_mae':float(np.mean(abs(y[tmask]-old[tmask]))),'matched':{},'full_2026':{},'loss_diagnostics':{},'variance':{},'forecasts':[]}
 compare={'deployed':None,'prior_challenger':old,'selected':selected,**{k:preds[k] for k in eval_cs}}
 for name,p in compare.items():
  if p is None:report['matched'][name]=met(y[ii],b);continue
  cal=slope(y[tmask],p[tmask]);d=abs(p[ii]-y[ii])-abs(old[ii]-y[ii]);report['matched'][name]={**met(y[ii],p[ii],cal),'delta_vs_prior':float(d.mean()),'week_block_ci95_vs_prior':ci_delta(d,ww)};report['full_2026'][name]=met(y[s==2026],p[s==2026],cal)
 # Groups defined by PRIOR prediction to compare apples-to-apples.
 q=ii;yy=y[q];op=old[q];p=selected[q];ab=abs(op);ac=abs(yy)
 masks={'forecast_0_7':ab<7,'forecast_7_14':(ab>=7)&(ab<14),'forecast_14_21':(ab>=14)&(ab<21),'forecast_21_plus':ab>=21,'actual_0_7':ac<7,'actual_7_14':(ac>=7)&(ac<14),'actual_14_28':(ac>=14)&(ac<28),'actual_28_plus':ac>=28,'cross_conference':X[q,37]>0,'conference_game':X[q,37]==0,'neutral':X[q,5]==0,'non_neutral':X[q,5]==1}
 for week in sorted(set(ww)):masks['week_'+str(week)]=ww==week
 report['loss_diagnostics']={'prior':err_stats(yy,op),'selected':err_stats(yy,p),'slices_prior_bins':slices(yy,p,masks,op),'forecast_slope_prior':float(np.dot(op,yy)/np.dot(op,op)),'forecast_slope_selected':float(np.dot(p,yy)/np.dot(p,p))}
 # Actual-margin groups as postgame explanations only, never model inputs.
 names={}
 for year in range(2022,2027):
  sc=pd.read_csv(Path('data')/f'schedule_{year}.csv',skipinitialspace=True)
  names.update({str(int(r.game_id)):(r.home_team,r.away_team) for r in sc.itertuples() if pd.notna(r.game_id)})
 report['loss_diagnostics']['worst_prior']=[{'id':rows[q[j]]['id'],'home':names.get(rows[q[j]]['id'],('',''))[0],'away':names.get(rows[q[j]]['id'],('',''))[1],'actual':float(yy[j]),'prior':float(op[j]),'selected':float(p[j]),'prior_absolute_error':float(abs(op[j]-yy[j]))} for j in np.argsort(abs(op-yy))[-10:][::-1]]
 # Estimate prediction instability via block bootstrap, not irreducible error or true bias/variance decomposition.
 cutoff=min(ww);tr=np.where((s<2026)|((s==2026)&(w<cutoff)))[0];blocks=np.unique(s[tr]*100+w[tr]);block_idx=[tr[s[tr]*100+w[tr]==k] for k in blocks];rng=np.random.default_rng(17)
 bootcs=[dict(name='weak_ridge_full',group='original_full',kind='ridge',alpha=.0001),dict(name='heavy_ridge_full',group='original_full',kind='ridge',alpha=.15),next(c for c in res if c['group']=='rating_dedup'),best]
 if chosen is not None:bootcs.append(chosen)
 draws=rng.integers(0,len(blocks),(60,len(blocks)));boot_idx=[np.concatenate([block_idx[k] for k in draw]) for draw in draws]
 def sdstat(pp):
  sd=np.std(pp,axis=0,ddof=1);return dict(mean_prediction_sd=float(sd.mean()),median_prediction_sd=float(np.median(sd)),p90_prediction_sd=float(np.quantile(sd,.9)))
 old_boot=np.array([old_predict(rows,idx,ii) for idx in boot_idx]);report['variance']['prior_challenger']=sdstat(old_boot)
 for c in {c['name']:c for c in bootcs}.values():
  pp=np.array([predict(c,X,y,s,idx,ii) for idx in boot_idx]);report['variance'][c['name']]=sdstat(pp)
  if chosen and c['name']==chosen['name']:report['variance']['selected']=sdstat(old_boot*(1-weight)+weight*pp)
 # Future locked predictions computed using only completed prior weeks, not same-week results.
 future=[r for r in json.loads(a.features.read_text()) if r['season']==2026 and r['y'] is None]
 for week in sorted({r['week'] for r in future}):
  fr=[r for r in future if r['week']==week];allr=rows+fr;XX=matrix(allr);si=np.r_[s,np.full(len(fr),2026)];yy2=np.r_[y,np.full(len(fr),np.nan)];tr=np.where((s<2026)|((s==2026)&(w<week)))[0];te=np.arange(n,n+len(fr))
  oldf=old_predict(allr,tr,te);pf=oldf if chosen is None else oldf*(1-weight)+weight*predict(chosen,XX,yy2,si,tr,te)
  cal=slope(y[tmask],selected[tmask])
  for r,o,pr in zip(fr,oldf,pf):report['forecasts'].append({'id':r['id'],'home':r['h'],'away':r['a'],'prior':float(o),'new':float(pr),'new_win_probability':float(expit(pr*cal))})
 report['notes']=['2023–25 rolling tuning (each fold trains on earlier games); 2026 previously examined and is retrospective.','Prior challenger recipe was itself selected on 2024–25, so historical comparisons against it are not independent.','Week-block CIs do not address all search uncertainty; few clusters.','Bootstrap SD measures prediction instability conditional on observed features, not total expected forecast error.','No personnel inputs; all actual-margin bins are postgame diagnostic only.']
 a.output.write_text(json.dumps(report,indent=2,allow_nan=False));print('DONE',report['matched'],flush=True)
if __name__=='__main__':main()
