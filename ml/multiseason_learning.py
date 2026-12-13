import json, concurrent.futures, pandas as pd, numpy as np
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error,brier_score_loss,log_loss
from scipy.special import expit
from pathlib import Path
import advanced_learning as A
def season(y):
 s=pd.read_csv(f'https://raw.githubusercontent.com/sportsdataverse/cfbfastR-data/main/schedules/csv/cfb_schedules_{y}.csv',skipinitialspace=True)
 s=s[s.season_type.eq('regular')&(s.home_division.eq('fbs')|s.away_division.eq('fbs'))].copy()
 s=s.dropna(subset=['game_id','home_id','away_id','start_date','week','neutral_site','home_points','away_points'])
 s=s[s.completed.astype(str).str.lower().eq('true')&s.home_points.ne(s.away_points)].drop_duplicates('game_id')
 s['t']=pd.to_datetime(s.start_date,utc=True,errors='coerce').map(lambda t:int(t.timestamp()))
 led=[[str(int(r.game_id)),int(r.week),str(int(r.home_id)),str(int(r.away_id)),float(r.home_points),float(r.away_points),bool(r.neutral_site),int(r.t),'post'] for r in s.itertuples()]
 g,d=A.load(led,pd.read_parquet(f'https://raw.githubusercontent.com/sportsdataverse/cfbfastR-cfb-data/main/cfb/adv_team_gamelog/parquet/adv_team_gamelog_{y}.parquet'))
 rows=[{**r,'season':y,'time':y*100+r['week']} for r in A.build(g,d) if r['y'] is not None]
 bench={str(int(r.game_id)):float(1/(1+10**((r.away_pregame_elo-r.home_pregame_elo)/400))) for r in s.itertuples() if pd.notna(r.home_pregame_elo) and pd.notna(r.away_pregame_elo)}
 cov={'finals':len(g),'advanced_matched':int(d.game_id.nunique()),'eligible':len(rows)}
 print('COVERAGE',y,cov,flush=True)
 return y,rows,bench,cov
with concurrent.futures.ThreadPoolExecutor(3) as ex:
 data=list(ex.map(season,range(2022,2027)))
rows=[r for _,a,_,_ in data for r in a];bench={k:v for _,_,b,_ in data for k,v in b.items()};cov={y:c for y,_,_,c in data}
assert min(c['eligible'] for c in cov.values())>400
groups={'score':list(range(6)),'full':list(range(21)),'compact':[0,1,2,3,4,5,6,7,10,11,20]}
configs=[{'name':f'{n}-ridge-{alpha}','kind':'ridge','ix':ix,'alpha':alpha} for n,ix in groups.items() for alpha in [.001,.01,.05,.15,.5]]
configs += [{'name':f'boost-{d}-{n}','kind':'boost','ix':groups['full'],'depth':d,'n':n,'lr':.035 if n==80 else .025} for d in [1,2,3] for n in [80,140]]
def fit(tr,te,c):
 ix=c['ix'];x=np.array([r['x'] for r in tr])[:,ix];y=np.array([r['y'] for r in tr]);s=np.maximum(np.sqrt(np.mean(x*x,axis=0)),1e-6);z=x/s;zz=np.vstack([z,-z]);yy=np.r_[y,-y]
 if c['kind']=='ridge':m=Ridge(alpha=len(zz)*c['alpha'],fit_intercept=False).fit(zz,yy)
 else:m=GradientBoostingRegressor(n_estimators=c['n'],max_depth=c['depth'],min_samples_leaf=30,learning_rate=c['lr'],loss='huber',random_state=42).fit(zz,yy)
 q=np.array([r['x'] for r in te])[:,ix]/s;return (m.predict(q)-m.predict(-q))/2
tuning=[];preds={}
for c in configs:
 hist=[]
 for y in [2024,2025]:
  tr=[r for r in rows if r['season']<y];te=[r for r in rows if r['season']==y]
  hist+=list(zip(te,fit(tr,te,c)))
 mae=float(np.mean([abs(r['y']-p) for r,p in hist]));tuning.append({'name':c['name'],'mae':mae,'config':c});preds[c['name']]=hist
 print('TUNE',c['name'],round(mae,4),flush=True)
tuning.sort(key=lambda r:r['mae'])
chosen=[next(x for x in tuning if x['name'].startswith('score-')),next(x for x in tuning if x['name'].startswith(('full-','compact-'))),next(x for x in tuning if x['name'].startswith('boost-'))]
def metrics(y,p,pr):
 return dict(n=len(y),mae=float(mean_absolute_error(y,p)),rmse=float(np.sqrt(mean_squared_error(y,p))),brier=float(brier_score_loss(y>0,pr)),accuracy=float(np.mean((pr>=.5)==(y>0))),logloss=float(log_loss(y>0,pr,labels=[False,True])))
models=[];outs={}
for x in chosen:
 c=x['config'];hist=preds[x['name']];yy=np.array([r['y']>0 for r,p in hist]);xx=np.array([p for r,p in hist]).reshape(-1,1)
 slope=float(np.clip(LogisticRegression(fit_intercept=False).fit(xx,yy).coef_[0,0],.015,.3))
 out=[]
 # fit once on prior seasons; update within 2026 only with completed prior weeks for ridge; fixed prior-season boosting for computational feasibility, disclosed.
 te=[r for r in rows if r['season']==2026]
 if c['kind']=='boost':out=[(r,float(p),float(expit(p*slope))) for r,p in zip(te,fit([r for r in rows if r['season']<2026],te,c))]
 else:
  for w in sorted(set(r['week'] for r in te)):
   tr=[r for r in rows if r['time']<202600+w];ev=[r for r in te if r['week']==w]
   out.extend((r,float(p),float(expit(p*slope))) for r,p in zip(ev,fit(tr,ev,c)))
 y=np.array([r['y'] for r,p,pr in out]);p=np.array([p for r,p,pr in out]);pr=np.array([pr for r,p,pr in out])
 m={'name':x['name'],**metrics(y,p,pr),'calibration_slope':slope,'fit': 'fixed 2022-25' if c['kind']=='boost' else 'expanding through prior week'};models.append(m);outs[x['name']]=out
 print('EVAL',m,flush=True)
out=outs[models[1]['name']];pairs=[(r,pr,bench[r['id']]) for r,p,pr in out if r['id'] in bench];y=np.array([r['y']>0 for r,pr,b in pairs]);pr=np.array([pr for r,pr,b in pairs]);bp=np.array([b for r,pr,b in pairs])
benchmark=dict(n=len(y),elo_accuracy=float(np.mean((bp>=.5)==y)),elo_brier=float(brier_score_loss(y,bp)),ml_accuracy=float(np.mean((pr>=.5)==y)),ml_brier=float(brier_score_loss(y,pr)),note='Provider archived pregame Elo; 400-point logistic conversion; not a market or FPI forecast.')
report={'coverage':cov,'total_eligible':len(rows),'configs':len(configs),'tuning_seasons':[2024,2025],'evaluation_season':2026,'top_tuning':tuning[:6],'models':models,'benchmark':benchmark,'method':'2022-23 initial training, 2024-25 season-held-out tuning, 2026 retrospective evaluation. Prior-week features only. Ridge expands through prior weeks; boosting frozen after 2025. Exploratory research, not prospective evidence.'}
Path('report.json').write_text(json.dumps(report,allow_nan=False));print('REPORT',json.dumps(report,separators=(',',':')),flush=True)

