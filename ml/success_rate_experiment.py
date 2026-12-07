import json,math,os
import numpy as np,pandas as pd
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error,brier_score_loss,log_loss
from scipy.special import expit
from pathlib import Path
COLS=['EPA_per_play','EPA_passing_per_play','EPA_rushing_per_play','EPA_explosive_rate','first_downs_created_rate','yards_per_play','EPA_success_rate','EPA_success_pass_rate','EPA_success_rush_rate']
NAMES=['scoring offense','scoring defense','recent scoring form','opponent scoring strength','win rate','home venue']+[f'{s} {c}' for c in COLS for s in ['adjusted offense','adjusted defense']]+['passing matchup interaction','rushing matchup interaction','recent net EPA']
MODELS=['score_ridge','advanced_ridge','gradient_boost','ensemble']
def load(ledger,adv):
 g=pd.DataFrame(ledger,columns=['id','week','h','a','hs','as','neutral','t','status']);g[['id','h','a']]=g[['id','h','a']].astype(str)
 assert g.id.is_unique and len(g)>800
 d=adv.copy()
 for c in ['game_id','team_id','opponent_id']:d[c]=d[c].astype(str).str.replace(r'\.0$','',regex=True)
 d=d.merge(g,on=None,left_on='game_id',right_on='id',how='inner',validate='many_to_one',suffixes=('','_ledger'))
 ok=((d.team_id==d.h)&(d.opponent_id==d.a)&(d.points_for==d.hs)&(d.points_against==d['as']))|((d.team_id==d.a)&(d.opponent_id==d.h)&(d.points_for==d['as'])&(d.points_against==d.hs))
 d=d[ok&(d.status=='post')].drop_duplicates(['game_id','team_id'])
 d=d[d.groupby('game_id').team_id.transform('size').eq(2)].copy()
 d[COLS]=d[COLS].apply(pd.to_numeric,errors='coerce')
 d=d.dropna(subset=COLS)
 d=d[d.groupby('game_id').team_id.transform('size').eq(2)].copy()
 return g,d
def build(g,d):
 out=[]
 for w in sorted(g.week.unique()):
  target=g[g.week==w]; cutoff=target.t.min()
  past=g[(g.week<w)&(g.t+14400<cutoff)&(g.status=='post')&(g.hs!=g['as'])]
  if len(past)<80:continue
  rr=pd.concat([past[['h','a','hs','as','t']].rename(columns={'h':'team','a':'opp','hs':'pf','as':'pa'}),past[['a','h','as','hs','t']].rename(columns={'a':'team','h':'opp','as':'pf','hs':'pa'})]).sort_values('t')
  rr['m']=rr.pf-rr.pa; rr['won']=(rr.m>0).astype(float)
  b=rr.groupby('team').agg(n=('m','size'),off=('pf','mean'),de=('pa','mean'),m=('m','mean'),win=('won','mean'))
  b['recent']=rr.groupby('team').m.apply(lambda x:x.tail(3).mean())
  b['sos']=rr.assign(os=rr.opp.map(b.m)).groupby('team').os.mean()
  b['cov']=rr.assign(os=rr.opp.map(b.m).notna()).groupby('team').os.mean()
  ap=d[d.game_id.isin(past.id)].copy()
  if ap.empty:continue
  ap['wgt']=2.**(-(w-ap['week_ledger'])/4) if 'week_ledger' in ap else 2.**(-(w-ap.week)/4)
  ids=sorted(set(ap.team_id)|set(ap.opponent_id)); idx={k:i for i,k in enumerate(ids)}
  n=len(ids); A=np.zeros((len(ap),2*n)); A[np.arange(len(ap)),ap.team_id.map(idx)]=1;A[np.arange(len(ap)),n+ap.opponent_id.map(idx)]=1
  Y=ap[COLS].to_numpy(float); wg=ap.wgt.to_numpy(); mu=np.average(Y,axis=0,weights=wg)
  coef=np.linalg.solve(A.T@(A*wg[:,None])+np.eye(2*n)*3,A.T@((Y-mu)*wg[:,None]))
  counts=ap.groupby('team_id').size()
  recent={}
  for tid,z in ap.sort_values('t').groupby('team_id'):
   v=z.tail(3); other=ap.set_index(['game_id','team_id']).EPA_per_play
   recent[tid]=float(np.mean([a.EPA_per_play-other.loc[(a.game_id,a.opponent_id)] for a in v.itertuples()]))
  for _,r in target.iterrows():
   h,a=r.h,r.a
   if h not in b.index or a not in b.index or h not in idx or a not in idx or min(counts.get(h,0),counts.get(a,0))<2:continue
   H,B=b.loc[h],b.loc[a]
   if min(H.n,B.n)<2 or min(H['cov'],B['cov'])<.5 or pd.isna(r.neutral):continue
   v=0. if r.neutral else 1.
   x=[H.off-B.off,B.de-H.de,(H.recent-H.m)-(B.recent-B.m),H.sos-B.sos,H.win-B.win,v]
   hi,ai=idx[h],idx[a]; oh,oa=coef[hi],coef[ai]; dh,da=coef[n+hi],coef[n+ai]
   for j in range(len(COLS)):x.extend([oh[j]-oa[j],da[j]-dh[j]])
   x.extend([oh[1]*da[1]-oa[1]*dh[1],oh[2]*da[2]-oa[2]*dh[2],recent[h]-recent[a]])
   if not np.isfinite(x).all():continue
   y=float(r.hs-r['as']) if r.status=='post' and r.hs!=r['as'] else None
   out.append(dict(id=r.id,week=int(w),h=h,a=a,t=int(r.t),x=x,y=y,base=float(H.m-B.m+2.4*v)))
 return out
def train(rows,kind,alpha=.05):
 X=np.array([r['x'] for r in rows]);y=np.array([r['y'] for r in rows]); k=6 if kind=='score_ridge' else X.shape[1]
 X=X[:,:k]; scale=np.maximum(np.sqrt(np.mean(X*X,axis=0)),1e-6)
 z=X/scale; z=np.vstack([z,-z]); yy=np.r_[y,-y]
 if kind=='gradient_boost':m=GradientBoostingRegressor(n_estimators=100,max_depth=2,min_samples_leaf=20,learning_rate=.035,loss='huber',random_state=42).fit(z,yy)
 else:m=Ridge(alpha=len(z)*alpha,fit_intercept=False).fit(z,yy)
 def pred(r):
  zz=np.array([a['x'][:k] for a in r])/scale
  return (m.predict(zz)-m.predict(-zz))/2
 return pred, m, scale
def metrics(y,p,prob):
 return dict(n=len(y),mae=float(mean_absolute_error(y,p)),rmse=float(np.sqrt(mean_squared_error(y,p))),brier=float(brier_score_loss(y>0,prob)),accuracy=float(np.mean((prob>=.5)==(y>0))),logloss=float(log_loss(y>0,prob,labels=[False,True])),bias=float(np.mean(p-y)))
def run(g,d):
 rows=build(g,d); full=[r for r in rows if r['y'] is not None]; future=[r for r in rows if r['y'] is None and r['t']>pd.Timestamp.now(tz='UTC').timestamp()]
 weeks=sorted(set(r['week'] for r in full)); oof=[]
 for w in weeks:
  tr=[r for r in full if r['week']<w]; te=[r for r in full if r['week']==w]
  if len(tr)<80:continue
  pp={k:train(tr,k)[0](te) for k in MODELS[:3]}
  for i,r in enumerate(te):oof.append({**r,**{k:float(p[i]) for k,p in pp.items()}})
 tune=[r for r in oof if r['week']<=10]; hold=[r for r in oof if r['week']>=11]
 assert len(tune)>=100 and len(hold)>=100
 y=np.array([r['y'] for r in tune]); grid=[]
 for i in range(11):
  for j in range(11-i):
   w=np.array([i,j,10-i-j])/10;p=np.array([[r[k] for k in MODELS[:3]] for r in tune])@w;grid.append((mean_absolute_error(y,p),w))
 weights=min(grid,key=lambda x:x[0])[1]
 for r in oof:r['ensemble']=float(np.dot(weights,[r[k] for k in MODELS[:3]]))
 # Fit calibration only on earlier OOF predictions; symmetry via no intercept.
 def cal(hist,k):
  yy=np.array([r['y']>0 for r in hist]);xx=np.array([r[k] for r in hist]).reshape(-1,1)
  if len(hist)<50:return 1/10.3
  c=LogisticRegression(fit_intercept=False,C=1).fit(xx,yy).coef_[0,0]
  return float(np.clip(c,.015,.3))
 results={}
 yy=np.array([r['y'] for r in hold])
 for k in MODELS:
  p=np.array([r[k] for r in hold]);probs=np.array([expit(r[k]*cal([z for z in oof if z['week']<r['week']],k)) for r in hold])
  results[k]=metrics(yy,p,probs)
  for r,pr in zip(hold,probs):r[k+'_prob']=float(pr)
 bp=np.array([r['base'] for r in hold]);results['raw_scoring_baseline']=metrics(yy,bp,expit(bp/10.3))
 models={k:train(full,k) for k in MODELS[:3]};up=[]
 for r in future:
  p={k:float(models[k][0]([r])[0]) for k in MODELS[:3]};p['ensemble']=float(np.dot(weights,[p[k] for k in MODELS[:3]]))
  up.append(dict(id=r['id'],h=r['h'],a=r['a'],features=r['x'],forecasts={k:{'margin':p[k],'probability':float(expit(p[k]*cal(oof,k)))} for k in MODELS}))
 ridge,scale=models['advanced_ridge'][1:]; coefficients=[{'feature':n,'coefficient':float(b/s),'standardized':float(b)} for n,b,s in zip(NAMES,ridge.coef_,scale)]
 # Remove each advanced feature group, train fixed ridge each holdout week, same games.
 groups={'EPA overall':[6,7],'passing EPA':[8,9,24],'rushing EPA':[10,11,25],'explosiveness':[12,13],'first-down creation':[14,15],'yards per play':[16,17],'success rates':[18,19,20,21,22,23],'recency net EPA':[26]}
 ablation={}
 for name,ix in groups.items():
  temp=[]
  for w in sorted(set(r['week'] for r in hold)):
   tr=[{**r,'x':[0 if i in ix else v for i,v in enumerate(r['x'])]} for r in full if r['week']<w];te=[{**r,'x':[0 if i in ix else v for i,v in enumerate(r['x'])]} for r in full if r['week']==w]
   pred=train(tr,'advanced_ridge')[0](te);temp.extend(abs(r['y']-p) for r,p in zip(te,pred))
  ablation[name]=float(np.mean(temp)-results['advanced_ridge']['mae'])
 return {'season':2026,'matched_games':int(d.game_id.nunique()),'training_games':len(full),'tuning_games':len(tune),'holdout_games':len(hold),'metrics':results,'ensemble_weights':dict(zip(MODELS[:3],map(float,weights))),'calibration':{k:cal(oof,k) for k in MODELS},'weights':coefficients,'ablation_mae_delta':ablation,'upcoming':up,'feature_names':NAMES,'week14':[{'id':r['id'],'actual':r['y'],**{k:round(r[k],4) for k in MODELS}} for r in hold if r['week']==14],'notes':'2026 chronological replay; prior completed weeks only, 4h kickoff buffer; ridge opponent adjustment with 4-week half-life; true EPA success-rate features are included; first-down creation kept distinct; no injury adjustment; same-game model comparisons; retrospective, not independent prospective test.'},hold
if __name__=='__main__':
 g,d=load(json.load(open('ledger.json')),pd.read_parquet('adv2026.parquet'))
 z=pd.read_parquet('situational2026.parquet').rename(columns={'pos_team_id':'team_id'})
 cols=['EPA_success_rate','EPA_success_pass_rate','EPA_success_rush_rate']
 for c in ['game_id','team_id']:z[c]=z[c].astype(str).str.replace(r'\.0$','',regex=True)
 assert not z.duplicated(['game_id','team_id']).any()
 d=d.merge(z[['game_id','team_id']+cols],on=['game_id','team_id'],how='left',validate='one_to_one')
 assert d[cols].notna().all().all()
 report,hold=run(g,d)
 Path('success_report.json').write_text(json.dumps(report,allow_nan=False))
 Path('success_replay.json').write_text(json.dumps(hold,allow_nan=False))
 print(json.dumps(report['metrics'],indent=2))
