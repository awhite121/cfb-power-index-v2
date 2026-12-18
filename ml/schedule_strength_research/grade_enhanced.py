"""Grade a frozen shadow lock with canonical cfb.games final-score JSON export; no fitting or rewrites."""
import argparse,json,math
from pathlib import Path
from datetime import datetime
def dt(t):return datetime.fromisoformat(t.replace('Z','+00:00'))
def grade(lock,games):
 g={str(r['game_id']):r for r in games};rows=[]
 for f in lock['games']:
  r=g.get(f['id'])
  if not r or r['status']!='post' or r.get('home_score') is None or r.get('away_score') is None:continue
  assert (str(r['home_id']),str(r['away_id']))==(f['home'],f['away']),f'orientation changed {f["id"]}'
  assert dt(lock['locked_utc'])<dt(f['kickoff_utc'])==dt(r['kickoff']),f'kickoff changed {f["id"]}'
  y=float(r['home_score'])-float(r['away_score']);rows.append({'id':f['id'],'actual':y,'baseline':f['baseline']['home_margin'],'phase':f['phase_margin'],'enhanced':f['margin'],'baseline_p':f['baseline']['home_win_probability'],'constant_p':f['constant']['home_probability'],'conditional_p':f['conditional']['home_probability'],'constant_80':f['constant']['intervals']['0.8'],'conditional_80':f['conditional']['intervals']['0.8']})
 n=len(rows);out={'n_locked':len(lock['games']),'n_final':n,'games':rows,'scores':{}}
 if not n:return out
 for k in ['baseline','phase','enhanced']:
  e=[r[k]-r['actual'] for r in rows];out['scores'][k]={'mae':sum(map(abs,e))/n,'rmse':math.sqrt(sum(v*v for v in e)/n),'winner_accuracy':sum((r[k]>0)==(r['actual']>0) for r in rows)/n}
 for k in ['baseline','constant','conditional']:
  out['scores'][k+'_probability']={'brier':sum((r[k+'_p']-(r['actual']>0))**2 for r in rows)/n}
 for k in ['constant','conditional']:
  out['scores'][k+'_interval']={'coverage_80':sum(r[k+'_80'][0]<=r['actual']<=r[k+'_80'][1] for r in rows)/n}
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('lock');p.add_argument('final_scores');a=p.parse_args();print(json.dumps(grade(json.load(open(a.lock)),json.load(open(a.final_scores))),indent=2))
