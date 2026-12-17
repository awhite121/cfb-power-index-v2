"""Isolated research: select on 2024-25 only; report 2026 replay separately.
All home-perspective margins are antisymmetric and trained on earlier seasons.
2026 has been inspected in prior research, so this is NOT a fresh holdout.
"""
import argparse,json,itertools
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit
from sklearn.linear_model import Ridge,HuberRegressor,LogisticRegression
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error,brier_score_loss

GROUPS={'score':list(range(6)),'epa':list(range(21)),'rating':list(range(21,28))+[5],'score_rating':list(range(6))+list(range(21,28)),'epa_rating':list(range(28)),'compact_rating':[0,1,2,3,4,5,6,7,8,9,10,11,20]+list(range(21,28))}

def configs():
 c=[dict(name=f'{g}_ridge_{a}',group=g,kind='ridge',alpha=a) for g in GROUPS for a in [.0001,.001,.01,.05,.15,.5]]
 c += [dict(name=f'{g}_huber_{e}_{a}',group=g,kind='huber',epsilon=e,alpha=a) for g in ['rating','score_rating','epa_rating','compact_rating'] for e in [1.15,1.5,2.] for a in [.001,.03]]
 c += [dict(name=f'{g}_boost_{l}_{d}',group=g,kind='boost',loss=l,depth=d) for g in ['epa','epa_rating'] for l in ['huber','absolute_error'] for d in [1,2,3]]
 return c

def fit(tr,te,c):
 ix=GROUPS[c['group']]; x=np.array([r['x'] for r in tr])[:,ix]; y=np.array([r['y'] for r in tr]);s=np.maximum(np.sqrt(np.mean(x*x,axis=0)),1e-6);z=x/s;zz=np.vstack([z,-z]);yy=np.r_[y,-y]
 if c['kind']=='ridge':m=Ridge(alpha=len(zz)*c['alpha'],fit_intercept=False).fit(zz,yy)
 elif c['kind']=='huber':m=HuberRegressor(epsilon=c['epsilon'],alpha=len(zz)*c['alpha'],fit_intercept=False,max_iter=250).fit(zz,yy)
 else:m=GradientBoostingRegressor(n_estimators=100,max_depth=c['depth'],min_samples_leaf=30,learning_rate=.035,loss=c['loss'],random_state=42).fit(zz,yy)
 q=np.array([r['x'] for r in te])[:,ix]/s;return (m.predict(q)-m.predict(-q))/2

def metrics(y,p,slope=None):
 y=np.array(y);p=np.array(p);r=dict(n=len(y),mae=float(np.mean(abs(y-p))),rmse=float(np.sqrt(np.mean((y-p)**2))),accuracy=float(np.mean((y>0)==(p>0))),bias=float(np.mean(p-y)))
 if slope is not None:r['brier']=float(brier_score_loss(y>0,expit(p*slope)))
 return r

def slope(y,p):return float(np.clip(LogisticRegression(fit_intercept=False).fit(np.array(p).reshape(-1,1),np.array(y)>0).coef_[0,0],.015,.3))

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--features',type=Path,default=Path('challenger_features.json'));ap.add_argument('--reference',type=Path,default=Path('data/current_replay.json'));ap.add_argument('--output',type=Path,default=Path('challenger_report.json'));args=ap.parse_args()
 rows=json.loads(args.features.read_text());full=[r for r in rows if r['y'] is not None];tune=[r for r in full if r['season'] in (2024,2025)];yt=np.array([r['y'] for r in tune]);ev=[r for r in full if r['season']==2026];ye=np.array([r['y'] for r in ev]); future=[r for r in rows if r['season']==2026 and r['y'] is None]
 assert len(tune)>1000 and len(ev)>400
 allc=configs();tp={};rank=[]
 for c in allc:
  p=np.concatenate([fit([r for r in full if r['season']<y],[r for r in tune if r['season']==y],c) for y in [2024,2025]])
  tp[c['name']]=p;rank.append({**c,'tune_mae':float(np.mean(abs(yt-p)))})
  print('TUNE',c['name'],round(rank[-1]['tune_mae'],4),flush=True)
 rank.sort(key=lambda c:c['tune_mae']);chosen=rank[0]; best_rating=next(c for c in rank if c['group']=='rating');best_existing=next(c for c in rank if c['group'] in ['score','epa']);best_aug=next(c for c in rank if c['group'] in ['score_rating','epa_rating','compact_rating']);best_huber=next(c for c in rank if c['kind']=='huber');best_boost=next(c for c in rank if c['kind']=='boost');base_configs=[dict(name='current_score',group='score',kind='ridge',alpha=.05),dict(name='current_epa',group='epa',kind='ridge',alpha=.05),dict(name='current_boost',group='epa',kind='boost',loss='huber',depth=2)]
 # Tune fixed mixture with a schedule-strength rating predictor, not original production PI.
 # Sweep nonnegative weights using prior-season tuning forecasts only.
 mix_c=[best_existing,best_aug,best_rating]; mix_t=np.column_stack([tp[c['name']] for c in mix_c]);grid=[np.array([i,j,10-i-j])/10 for i in range(11) for j in range(11-i)];w=min(grid,key=lambda w:np.mean(abs(yt-mix_t@w)));print('MIX',w,flush=True)
 unique={c['name']:c for c in [chosen,best_rating,best_existing,best_aug,best_huber,best_boost]+base_configs};ep={};fp={};results={}
 for n,c in unique.items():
  train=[r for r in full if r['season']<2026];ep[n]=fit(train,ev,c);fp[n]=fit(full,future,c);p_t=tp.get(n)
  if p_t is None:p_t=np.concatenate([fit([r for r in full if r['season']<y],[r for r in tune if r['season']==y],c) for y in [2024,2025]])
  tp[n]=p_t;results[n]={'tune':metrics(yt,p_t,slope(yt,p_t)),'evaluation_2026':metrics(ye,ep[n],slope(yt,p_t))}
 ep['rating_blend']=np.column_stack([ep[c['name']] for c in mix_c])@w;fp['rating_blend']=np.column_stack([fp[c['name']] for c in mix_c])@w;tp['rating_blend']=mix_t@w
 for k,v in [('tune',tp),('eval',ep),('forecast',fp)]:v['fixed_current_recipe']=np.column_stack([v[c['name']] for c in base_configs])@np.array([.6,.2,.2])
 for n in ['rating_blend','fixed_current_recipe']:results[n]={'tune':metrics(yt,tp[n],slope(yt,tp[n])),'evaluation_2026':metrics(ye,ep[n],slope(yt,tp[n]))}
 # Select either blend or single best only by 2024/25 MAE; not by 2026 results.
 winner=min([chosen['name'],'rating_blend'],key=lambda n:np.mean(abs(yt-tp[n])));print('SELECTED',winner,flush=True)
 # Refit selected challenger through prior weeks in 2026: same update chronology as deployed replay.
 # Compare a fixed-past-season evaluation and expanding variant; do not choose off 2026.
 def predict_selected(tr,te):return np.column_stack([fit(tr,te,c) for c in mix_c])@w if winner=='rating_blend' else fit(tr,te,chosen)
 rolling={}
 for week in sorted({r['week'] for r in ev}):
  tr=[r for r in full if r['season']<2026 or (r['season']==2026 and r['week']<week)];te=[r for r in ev if r['week']==week];p=predict_selected(tr,te);rolling.update({r['id']:float(v) for r,v in zip(te,p)})
 pe=np.array([rolling[r['id']] for r in ev]);results['rolling_selected']={'evaluation_2026':metrics(ye,pe,slope(yt,tp[winner]))}
 ref=json.loads(args.reference.read_text()) if args.reference.exists() else []; byid={r['id']:i for i,r in enumerate(ev)};pairs=[r for r in ref if str(r['game_id']) in byid and float(r['actual_margin'])==ev[byid[str(r['game_id'])]]['y']];ii=np.array([byid[str(r['game_id'])] for r in pairs],dtype=int)
 paired={}; compare={**ep,'rolling_selected':pe}; outrows=[]
 if len(ii):
  y=ye[ii];b=np.array([float(r['ensemble_margin']) for r in pairs]);paired['deployed_ensemble']=metrics(y,b);rng=np.random.default_rng(42)
  for n,p in compare.items():
   d=abs(p[ii]-y)-abs(b-y);boot=d[rng.integers(0,len(d),(3000,len(d)))].mean(axis=1);paired[n]={**metrics(y,p[ii]),'mae_delta':float(d.mean()),'paired_95_ci':np.quantile(boot,[.025,.975]).tolist()}
  outrows=[{'game_id':str(r['game_id']),'actual':float(r['actual_margin']),'deployed':float(r['ensemble_margin']),'challenger_fixed':float(ep[winner][i]),'challenger_rolling':float(pe[i])} for r,i in zip(pairs,ii)]
 # Selection's spread and probability estimates with prior-year tuning calibration; not ATS odds.
 forecasts=[]
 for i,r in enumerate(future):
  # playoff/bowl week frozen against prior-week completed data, not same-week outcomes
  tr=[z for z in full if z['season']<2026 or(z['season']==2026 and z['week']<r['week'])]; p=float(predict_selected(tr,[r])[0]); forecasts.append({'id':r['id'],'home':r['h'],'away':r['a'],'home_conference':r['home_conference'],'away_conference':r['away_conference'],'margin':p,'win_probability':float(expit(p*slope(yt,tp[winner]))),'rating_features':r['x'][21:],'current_recipe':float(fp['fixed_current_recipe'][i])})
 report={'data_counts':{str(y):sum(r['season']==y for r in full) for y in range(2022,2027)},'configs_tested':len(rank),'top_tuning':rank[:12],'selected':winner,'selected_config':chosen,'blend_candidates':[c['name'] for c in mix_c],'blend_weights':w.tolist(),'results':results,'paired_2026_current_replay':paired,'paired_count':len(ii),'reference_count':len(ref),'predictions':forecasts,'notes':['2024-25 selection only; 2026 is retrospective and previously inspected.','The rating component is a newly reconstructed schedule-adjusted margin proxy, NOT the original Power Index.','No personnel adjustment due to lack of historical timestamped reports.','The confidence interval is a game-level bootstrap and does not account for team/week dependence.']}
 args.output.write_text(json.dumps(report,indent=2,allow_nan=False));args.output.with_name('challenger_paired_replay.json').write_text(json.dumps(outrows,indent=2));print('RESULT',json.dumps({k:v for k,v in report.items() if k not in ['top_tuning','predictions']}),flush=True)
if __name__=='__main__':main()
