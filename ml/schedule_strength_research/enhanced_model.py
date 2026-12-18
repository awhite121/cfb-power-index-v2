"""Chronological feature ablations + empirical uncertainty; 2026 is reused replay."""
import json,hashlib,itertools
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
from scipy.special import expit
from sklearn.linear_model import Ridge,ElasticNet
from diagnostic_tuning import matrix,SETS,met,slope,ci_delta,err_stats
from phase_regularization import fitpred,FAMILIES as BASEF
from possession_qb_features import NAMES,FAMILIES
P=Path
def predict(c,X,y,s,tr,te,prior):
 if c['kind']=='prior':return prior
 ix=SETS[c['base']]+[48+i for f in c['families'] for i in FAMILIES[f]]
 a=X[tr][:,ix];b=X[te][:,ix];scale=np.maximum(np.sqrt(np.mean(a*a,axis=0)),1e-6);a=a/scale;b=b/scale
 if c['kind']=='elastic':
  beta=ElasticNet(alpha=c['alpha'],l1_ratio=.75,fit_intercept=False,max_iter=6000,tol=1e-4).fit(a,y[tr]).coef_
 else:
  fam=[next((f for f,l in BASEF.items() if j in l),next((f for f,l in FAMILIES.items() if j-48 in l),'venue')) for j in ix]
  pen=np.array([c['alpha']*fam.count(f)*(2 if f in FAMILIES else 1) for f in fam]);w=np.ones(len(tr))/len(tr)
  beta=np.linalg.solve(a.T@(a*w[:,None])+np.diag(pen),a.T@(w*y[tr]))
  if c['kind']=='huber':
   for _ in range(8):
    ww=w*np.minimum(1,12/np.maximum(abs(y[tr]-a@beta),1e-8));beta=np.linalg.solve(a.T@(a*ww[:,None])+np.diag(pen),a.T@(ww*y[tr]))
 return b@beta
def config():
 out=[dict(name='prior',kind='prior')]
 for base in ['hybrid','augmented_full']:
  for fs in [('drive',),('qb',),('talent',),('drive','qb'),('drive','talent'),('qb','talent'),('drive','qb','talent')]:
   for kind,alpha in [('ridge',.01),('ridge',.05),('elastic',.02),('elastic',.08),('huber',.03)]:
    out.append(dict(name=f'{base}_{"_".join(fs)}_{kind}_{alpha}',base=base,families=list(fs),kind=kind,alpha=alpha))
 return out
def contexts(rows,p):
 return np.column_stack([np.abs(p),[r['context']['pace'] for r in rows],[r['x'][37] for r in rows],[r['x'][36] for r in rows],[int(r['context']['qb_both']) for r in rows]])
def interval_model(rows,y,p,s):
 # Predict conditional absolute residual scale with earlier OOF residuals; calibrate independently in 2025.
 ix=(s>=2023)&(s<=2025);fit=(s>=2023)&(s<=2024);cal=s==2025
 x=contexts(rows,np.nan_to_num(p));mu=x[fit].mean(0);sd=np.maximum(x[fit].std(0),.01);z=(x-mu)/sd
 m=Ridge(alpha=40).fit(z[fit],np.log1p(abs(y[fit]-p[fit])))
 scale=np.clip(np.expm1(m.predict(z)),4,30);base=np.ones(len(y))*np.median(abs(y[fit]-p[fit]));out={}
 for name,sc in [('constant',base),('conditional',scale)]:
  # Symmetric empirical distribution calibrated on 2025, finite-sample absolute residual quantiles.
  e=(y[cal]-p[cal])/sc[cal];a=np.sort(abs(e));q={str(l):float(a[min(len(a)-1,int(np.ceil((len(a)+1)*l))-1)]) for l in [.8,.95]}
  out[name]={'quantiles':q,'residuals':e.tolist(),'scale_median':float(base[0]),'mean':mu.tolist(),'std':sd.tolist(),'coef':m.coef_.tolist(),'intercept':float(m.intercept_)}
 return out
def dist(mod,rows,p):
 x=contexts(rows,p);sc=np.ones(len(p))*mod['scale_median']
 if mod['conditional']:sc=np.clip(np.expm1((x-np.array(mod['mean']))/np.array(mod['std'])@np.array(mod['coef'])+mod['intercept']),4,30)
 e=np.array(mod['residuals']);e=np.r_[e,-e];pr=(.5+np.sum(p[:,None]+sc[:,None]*e>0,axis=1)+.5*np.sum(p[:,None]+sc[:,None]*e==0,axis=1))/(len(e)+1)
 return pr,{k:sc*v for k,v in mod['quantiles'].items()}
def assess_dist(mod,rows,p,y):
 pr,rad=dist(mod,rows,p);res={'brier':float(np.mean((pr-(y>0))**2)),'logloss':float(-np.mean(np.where(y>0,np.log(pr),np.log1p(-pr))))}
 for k,r in rad.items():
  alpha=1-float(k);miss=np.maximum(abs(y-p)-r,0)
  res[k]={'coverage':float(np.mean(abs(y-p)<=r)),'mean_width':float(np.mean(2*r)),'interval_score':float(np.mean(2*r+2/alpha*miss))}
 return res
def main():
 raw=json.load(open('enhanced_features.json'));rows=[r for r in raw if r['y'] is not None];future=[r for r in raw if r['y'] is None and r['season']==2026];allrows=rows+future
 X=np.column_stack([matrix(allrows),[r['extra'] for r in allrows]]);n=len(rows);y=np.array([r['y'] if r['y'] is not None else np.nan for r in allrows]);s=np.array([r['season'] for r in allrows]);w=np.array([r['week'] for r in allrows]);hist=(s>=2023)&(s<=2025);valid=s==2026;valid[n:]=False
 cs=json.load(open('phase_regularization_report.json'))['choices'];folds=[];prior=np.full(len(y),np.nan)
 for yr in [2023,2024,2025,2026]:
  for wk in sorted(set(w[(s==yr)&np.isfinite(y)])):
   tr=np.where((s<yr)|((s==yr)&(w<wk)&np.isfinite(y)))[0];te=np.where((s==yr)&(w==wk)&np.isfinite(y))[0]
   folds.append((yr,wk,tr,te));prior[te]=fitpred(cs['early' if wk<11 else 'late']['selected'],X[:,:48],y,s,tr,te)
 cfg=config();preds={};print('baseline',np.mean(abs(prior[hist]-y[hist])),flush=True)
 for c in cfg:
  q=np.full(len(y),np.nan)
  for yr,wk,tr,te in folds:
   if yr==2026:break
   q[te]=predict(c,X,y,s,tr,te,prior[te])
  preds[c['name']]=q
 def choose(mask,allow=None):
  opts=[(float(np.mean(abs(prior[mask]-y[mask]))),cfg[0],0.)]
  for c in cfg[1:]:
   if allow and not allow(c):continue
   for weight in [.25,.5,.75,1.]:
    q=weight*preds[c['name']][mask]+(1-weight)*prior[mask];opts.append((float(np.mean(abs(q-y[mask]))),c,weight))
  return min(opts,key=lambda a:a[0])
 choices={p:choose(hist&m) for p,m in [('early',w<11),('late',w>=11)]};print('chosen',choices,flush=True)
 ablation={}
 for f in FAMILIES:
  ablation[f]={p:choose(hist&m,lambda c:c['families']==[f]) for p,m in [('early',w<11),('late',w>=11)]}
 nested={}
 for yr in [2024,2025]:
  nested[yr]={}
  for p,m in [('early',w<11),('late',w>=11)]:
   v,c,b=choose((s>=2023)&(s<yr)&m);t=(s==yr)&m;q=b*preds[c['name']][t]+(1-b)*prior[t]
   nested[yr][p]={'choice':c['name'],'weight':b,'mae':float(np.mean(abs(q-y[t]))),'prior':float(np.mean(abs(prior[t]-y[t])))}
 q=prior.copy()
 for yr,wk,tr,te in folds:
  v,c,b=choices['early' if wk<11 else 'late'];q[te]=(1-b)*prior[te]+b*predict(c,X,y,s,tr,te,prior[te])
 byid={r['id']:i for i,r in enumerate(rows)};ii=[];deployed=[]
 for r in json.load(open('data/current_replay_oriented.json')):
  j=byid[str(r['game_id'])];rr=rows[j];sign=1 if (rr['h'],rr['a'])==(str(r['home_id']),str(r['away_id'])) else -1 if r['neutral'] and (rr['a'],rr['h'])==(str(r['home_id']),str(r['away_id'])) else 0
  assert sign and y[j]==float(r['actual_margin'])*sign;ii.append(j);deployed.append(sign*float(r['ensemble_margin']))
 ii=np.array(ii);deployed=np.array(deployed);assert len(ii)==213
 out={'choices':choices,'candidate_count':len(cfg),'historical_ablation':ablation,'nested':nested,'results':{},'distributions':{},'forecasts':[],'matched_paired_ci95_vs_phase':ci_delta(abs(q[ii]-y[ii])-abs(prior[ii]-y[ii]),w[ii]),'matched_paired_ci95_vs_deployed':ci_delta(abs(q[ii]-y[ii])-abs(deployed-y[ii]),w[ii]),'loss':{}}
 for name,pr in [('phase',prior),('enhanced',q)]:
  k=slope(y[hist],pr[hist]);out['results'][name]={'historical':met(y[hist],pr[hist],k),'all_2026':met(y[valid],pr[valid],k),'matched_2026':met(y[ii],pr[ii],k)};out['loss'][name]=err_stats(y[ii],pr[ii])
 out['results']['deployed']={'matched_2026':met(y[ii],deployed)}
 models=interval_model(rows,y[:n],q[:n],s[:n])
 for typ,model in models.items():
  model['conditional']=typ=='conditional';out['distributions'][typ]={'all_2026':assess_dist(model,[allrows[j] for j in np.flatnonzero(valid)],q[valid],y[valid]),'matched_2026':assess_dist(model,[allrows[j] for j in ii],q[ii],y[ii])}
 # Conditional is a shadow alternative. Constant is conservative primary, predeclared.
 for wk in sorted(set(w[n:])):
  te=np.where((np.arange(len(y))>=n)&(w==wk))[0];tr=np.where((s<2026)|((s==2026)&(w<wk)&np.isfinite(y)))[0]
  prior[te]=fitpred(cs['early' if wk<11 else 'late']['selected'],X[:,:48],y,s,tr,te);v,c,b=choices['early' if wk<11 else 'late'];q[te]=(1-b)*prior[te]+b*predict(c,X,y,s,tr,te,prior[te])
  for j in te:
   r=allrows[j];f={'id':r['id'],'home':r['h'],'away':r['a'],'kickoff_utc':datetime.fromtimestamp(r['t'],timezone.utc).isoformat(),'phase_margin':float(prior[j]),'margin':float(q[j]),'context':r['context']}
   for typ,model in models.items():
    probs,rad=dist(model,[r],q[j:j+1]);f[typ]={'home_probability':float(probs[0]),'intervals':{k:[float(q[j]-v[0]),float(q[j]+v[0])] for k,v in rad.items()}}
   out['forecasts'].append(f)
 out['paired_forecasts']=[{'id':rows[j]['id'],'week':int(w[j]),'actual':float(y[j]),'phase':float(prior[j]),'enhanced':float(q[j]),'deployed':float(d)} for j,d in zip(ii,deployed)]
 P('enhanced_report.json').write_text(json.dumps(out,indent=2,allow_nan=False));P('enhanced_distribution.json').write_text(json.dumps(models,indent=2,allow_nan=False));print('RESULTS',out['results'],out['distributions'],flush=True)
if __name__=='__main__':main()
