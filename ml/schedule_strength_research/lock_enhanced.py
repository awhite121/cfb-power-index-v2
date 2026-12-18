"""Lock only canonical future, pregame games; refuse overwrites.
Canonical inputs are read-only DB exports. No production writes."""
import json,hashlib
from datetime import datetime,timezone
from pathlib import Path
P=Path
def dt(t):return datetime.fromisoformat(t.replace('Z','+00:00'))
def sha(f):return hashlib.sha256(P(f).read_bytes()).hexdigest()
def main():
 now=datetime.now(timezone.utc);r=json.load(open('enhanced_report.json'));g={x['game_id']:x for x in json.load(open('canonical_upcoming.json'))};b={x['game_id']:x for x in json.load(open('canonical_baselines.json'))};lock=[];excluded=[]
 for f in r['forecasts']:
  x=g.get(f['id']);y=b.get(f['id'])
  if not x or x['status']!='pre' or dt(x['kickoff'])<=now or dt(x['kickoff'])!=dt(f['kickoff_utc']) or not y or dt(y['generated_at'])>=min(now,dt(x['kickoff'])) or dt(y['kickoff_at_prediction'])!=dt(x['kickoff']):
   excluded.append({'id':f['id'],'reason':'canonical status/time/baseline check failed'});continue
  # Reorient the research forecast to canonical database home. Only neutral reversal permitted.
  sign=1 if (f['home'],f['away'])==(x['home_id'],x['away_id']) else -1 if x['neutral'] and (f['away'],f['home'])==(x['home_id'],x['away_id']) else 0
  if not sign:excluded.append({'id':f['id'],'reason':'team mismatch'});continue
  f={**f,'home':x['home_id'],'away':x['away_id'],'home_name':x['home_name'],'away_name':x['away_name'],'margin':sign*f['margin'],'phase_margin':sign*f['phase_margin']}
  for key in ['constant','conditional']:
   if sign<0:f[key]={'home_probability':1-f[key]['home_probability'],'intervals':{l:[-z[1],-z[0]] for l,z in f[key]['intervals'].items()}}
  f['baseline']={**y,'home_margin':float(y['home_margin']),'home_win_probability':float(y['home_win_probability'])}
  f['availability']={'verified_teams':x['availability_teams'],'status':'verified_context_only' if x['availability_teams']==2 else 'unknown_incomplete','applied_adjustment':False}
  lock.append(f)
 file=P('prospective_lock_2026-12-18.json');data={'locked_utc':now.isoformat(),'status':'research shadow; no production changes','choices':r['choices'],'primary_interval':'constant','preferred_existing_research':'phase model','source_hashes':{str(p):sha(p) for p in [P('enhanced_features.json'),P('enhanced_report.json'),P('enhanced_distribution.json'),P('possession_qb_features.py'),P('enhanced_model.py'),P('canonical_upcoming.json'),P('canonical_baselines.json')]+sorted(P('data').glob('drives_*.parquet'))+sorted(P('data').glob('passing_*.parquet'))+[P('data/recruiting_archive.csv'),P('diagnostic_features.json')]},'games':lock,'excluded':excluded}
 assert len(lock)>0
 with file.open('x') as out:json.dump(data,out,indent=2,allow_nan=False)
 print('locked',len(lock),'excluded',excluded,'at',now)
if __name__=='__main__':main()
