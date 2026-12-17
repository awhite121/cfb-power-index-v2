"""Second-stage experiment with the recovered original Power Index algorithm.
Tune only through 2025; evaluate 2026 retrospective exact game-id/orientation match.
"""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.special import expit
from tune_challenger import fit,metrics,slope,GROUPS
GROUPS.update({'rating_pi':GROUPS['rating']+[28],'score_rating_pi':GROUPS['score_rating']+[28],'epa_rating_pi':GROUPS['epa_rating']+[28],'pi_only':[28],'rating_no_conference':[5,21,25],'rating_conf_only':[5,21,22,23,24,25,26,27]})

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--features',type=Path,default=Path('challenger_features_pi.json'));ap.add_argument('--first-report',type=Path,default=Path('challenger_report.json'));ap.add_argument('--reference',type=Path,default=Path('data/current_replay_oriented.json'));ap.add_argument('--output',type=Path,default=Path('power_index_blend_report.json'));a=ap.parse_args();r=json.loads(a.features.read_text());first=json.loads(a.first_report.read_text());full=[x for x in r if x['y'] is not None];tune=[x for x in full if x['season'] in [2024,2025]];ev=[x for x in full if x['season']==2026];future=[x for x in r if x['season']==2026 and x['y'] is None];yt=np.array([x['y'] for x in tune]);ye=np.array([x['y'] for x in ev]);w=np.array(first['blend_weights']);base=[dict(name='score_ridge_0.01',group='score',kind='ridge',alpha=.01),dict(name='score_rating_ridge_0.0001',group='score_rating',kind='ridge',alpha=.0001),dict(name='rating_huber_1.15_0.001',group='rating',kind='huber',epsilon=1.15,alpha=.001)];assert [c['name'] for c in base]==first['blend_candidates']
 def basepred(tr,te):return np.column_stack([fit(tr,te,c) for c in base])@w
 def fixed(predict):return np.concatenate([predict([x for x in full if x['season']<s],[x for x in tune if x['season']==s]) for s in [2024,2025]])
 def raw(tr,te):return np.array([x['x'][28] for x in te])
 pbase=fixed(basepred);ppi=fixed(raw); candidate={'rating_blend':(basepred,pbase),'power_index':(raw,ppi)}
 best=None
 for weight in np.arange(0,1.01,.05):
  p=(1-weight)*pbase+weight*ppi;v=float(np.mean(abs(yt-p)))
  if best is None or v<best[0]:best=(v,float(weight),p)
 piw=best[1];candidate['weighted_pi_blend']=(lambda tr,te:(1-piw)*basepred(tr,te)+piw*raw(tr,te),best[2]);configs=[]
 for group in ['rating_pi','score_rating_pi','epa_rating_pi','pi_only','rating_no_conference','rating_conf_only']:
  for alpha in [.0001,.001,.01,.05,.15]:configs.append(dict(name=f'{group}_ridge_{alpha}',group=group,kind='ridge',alpha=alpha))
  for alpha in [.001,.03]:configs.append(dict(name=f'{group}_huber_{alpha}',group=group,kind='huber',alpha=alpha,epsilon=1.15))
 history=[]; cb={}
 for c in configs:
  f=lambda tr,te,c=c:fit(tr,te,c);p=fixed(f);mae=float(np.mean(abs(yt-p)));history.append({**c,'tune_mae':mae});cb[c['name']]=(f,p)
 history.sort(key=lambda x:x['tune_mae'])
 for group in ['rating_pi','score_rating_pi','epa_rating_pi','pi_only','rating_no_conference','rating_conf_only']:
  b=next(x for x in history if x['group']==group);candidate[b['name']]=cb[b['name']]
 # Model selection includes the old challenger and raw PI, but never sees 2026 labels.
 allowed=[n for n in candidate if 'no_conference' not in n and 'conf_only' not in n]
 selected=min(allowed,key=lambda n:np.mean(abs(yt-candidate[n][1])))
 # Reference orientation comes from canonical database ledger, not matching on outcome sign.
 ref=json.loads(a.reference.read_text());eid={x['id']:i for i,x in enumerate(ev)};pairs=[]
 for x in ref:
  if str(x['game_id']) not in eid:continue
  i=eid[str(x['game_id'])];z=ev[i];h,a_id=str(x['home_id']),str(x['away_id']);sign=1 if (z['h'],z['a'])==(h,a_id) else -1 if (z['h'],z['a'])==(a_id,h) and x['neutral'] else 0
  if sign and z['y']==float(x['actual_margin'])*sign:pairs.append((i,float(x['ensemble_margin'])*sign,x['week'],sign))
 ii=np.array([x[0] for x in pairs]);b=np.array([x[1] for x in pairs]);y=ye[ii];weeks=np.array([x[2] for x in pairs]);assert len(ii)==len(ref), (len(ii),len(ref));out={'selected':selected,'original_pi_weight':piw,'first_stage_configs':first['configs_tested'],'second_stage_configs':len(configs),'pi_weight_grid_size':21,'candidate_results':{},'tune_top':history[:12],'n_matched':len(ii),'reference':metrics(y,b),'reoriented_neutral_games':int(sum(x[3]==-1 for x in pairs)),'forecasts':[]}
 rng=np.random.default_rng(42);draw=rng.integers(0,len(ii),(5000,len(ii)));week_ids=np.unique(weeks);wd=rng.integers(0,len(week_ids),(5000,len(week_ids)))
 prs={}
 for n,(f,p) in candidate.items():
  fixedp=f([x for x in full if x['season']<2026],ev);rolling={}
  for week in sorted(set(x['week'] for x in ev)):
   tr=[x for x in full if x['season']<2026 or(x['season']==2026 and x['week']<week)];te=[x for x in ev if x['week']==week];rolling.update({z['id']:float(v) for z,v in zip(te,f(tr,te))})
  pr=np.array([rolling[x['id']] for x in ev]);prs[n]=pr;d=abs(pr[ii]-y)-abs(b-y);boot=d[draw].mean(axis=1);sums=np.array([d[weeks==v].sum() for v in week_ids]);cnts=np.array([sum(weeks==v) for v in week_ids]);wboot=sums[wd].sum(axis=1)/cnts[wd].sum(axis=1)
  out['candidate_results'][n]={'tune':metrics(yt,p,slope(yt,p)),'fixed_2026':metrics(ye,fixedp,slope(yt,p)),'rolling_2026':metrics(ye,pr,slope(yt,p)),'matched':{**metrics(y,pr[ii],slope(yt,p)),'delta':float(d.mean()),'game_bootstrap_ci95':np.quantile(boot,[.025,.975]).tolist(),'week_block_ci95':np.quantile(wboot,[.025,.975]).tolist()}}
  print(n,out['candidate_results'][n]['tune']['mae'],out['candidate_results'][n]['matched']['mae'],flush=True)
 f,p=candidate[selected];p_cal=slope(yt,p);selectedp=prs[selected];rp=prs['power_index'];mask=abs(rp[ii])>=14;out['large_pi_favorites']={'n':int(mask.sum()),'deployed':metrics(y[mask],b[mask]),'selected':metrics(y[mask],selectedp[ii][mask]),'power_index':metrics(y[mask],rp[ii][mask]),'mean_abs_deployed_margin':float(np.mean(abs(b[mask]))),'mean_abs_selected_margin':float(np.mean(abs(selectedp[ii][mask])))}
 for week in sorted(set(x['week'] for x in future)):
  tr=[x for x in full if x['season']<2026 or(x['season']==2026 and x['week']<week)];te=[x for x in future if x['week']==week];pred=f(tr,te);bl=basepred(tr,te)
  for z,v,q in zip(te,pred,bl):out['forecasts'].append(dict(id=z['id'],h=z['h'],a=z['a'],home_conference=z['home_conference'],away_conference=z['away_conference'],margin=float(v),probability=float(expit(v*p_cal)),rating_blend=float(q),power_index=z['x'][28],rating_features=z['x'][21:28]))
 out['notes']=['Historical Power Index reconstruction uses original scoring formula without historical preseason priors; Texas forecast reproduces +16.8.','2026 previously inspected; no prospective evidence.','Neutral-site designation verified before reversing one source home/away orientation.','Weight/config selection uses 2024-25 only.','Personnel adjustment withheld; insufficient historical complete reports.','Block interval resamples 5 late-season weeks; imprecise and exploratory.']
 Path(a.output).write_text(json.dumps(out,indent=2,allow_nan=False));print('SELECTED',selected,piw,flush=True)
if __name__=='__main__':main()
