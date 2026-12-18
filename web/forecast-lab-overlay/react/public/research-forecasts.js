'use strict';
(() => {
const $=id=>document.getElementById(id);
const cfp=new Set(['401874295','401874296','401874297','401874298']);
const tz='America/Chicago';
const formatTime=s=>{const normalized=String(s||'').replace(' ','T').replace(/([+-]\d{2})$/,'$1:00');const d=new Date(normalized);return Number.isFinite(d.getTime())?new Intl.DateTimeFormat('en-US',{timeZone:tz,month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZoneName:'short'}).format(d):'Timestamp unavailable';};
const fmt=(v,d=1)=>Number.isFinite(v)?v.toFixed(d):'—';
const pct=v=>Number.isFinite(v)?Math.round(v*100)+'%':'—';
const sign=v=>Number.isFinite(v)?(v>0?'+':'')+v.toFixed(1):'—';
let lock,phase={},scores=new Map(),filter='all',query='',lastUpdate=null,scoreError='',loading=false;
const opened=new Set();
function el(tag,cls,txt){const x=document.createElement(tag);if(cls)x.className=cls;if(txt!==undefined)x.textContent=txt;return x;}
function textDiv(txt,cls){return el('div',cls,txt)}
function clear(node){node.replaceChildren()}
function card(label,value,hint){const d=el('div','stat');d.append(textDiv(label,'label'),textDiv(value,'value'),textDiv(hint,'hint'));return d;}
function calcStatus(g){
 const s=scores.get(g.id);if(!s)return {label:'Score unavailable',grade:false,warning:true};
 const exact=String(s.home_id)===g.home&&String(s.away_id)===g.away;
 const reverse=s.neutral===true&&String(s.home_id)===g.away&&String(s.away_id)===g.home;
 if((!exact&&!reverse)||Date.parse(s.date)!==Date.parse(g.kickoff_utc))return {label:'Identity / time mismatch',grade:false,warning:true};
 if(s.state==='post'&&s.home_score!=null&&s.away_score!=null&&Number.isFinite(Number(s.home_score))&&Number.isFinite(Number(s.away_score))){
 const h=Number(exact?s.home_score:s.away_score),a=Number(exact?s.away_score:s.home_score);return {label:'Final',grade:true,h,a,margin:h-a,reverse};
 }
 return {label:s.state==='in'?'In progress':s.state==='pre'?'Pregame':'Not final',grade:false};
}
const models=[
 {name:'Live ensemble',tag:'Recorded production',m:g=>g.baseline.home_margin,p:g=>g.baseline.home_win_probability},
 {name:'Phase challenger',tag:'Preferred research',m:g=>g.phase_margin,p:g=>phase[g.id]},
 {name:'Expanded challenger',tag:'Possession + QB',m:g=>g.margin,p:g=>g.constant.home_probability}
];
function gradeRows(){return lock.games.map(g=>({g,s:calcStatus(g)})).filter(x=>x.s.grade)}
function modelStats(m,rows){
 if(!rows.length)return null;
 const err=rows.map(({g,s})=>m.m(g)-s.margin);
 const probs=rows.filter(({g})=>Number.isFinite(m.p(g)));
 return {mae:err.reduce((a,b)=>a+Math.abs(b),0)/err.length,rmse:Math.sqrt(err.reduce((a,b)=>a+b*b,0)/err.length),acc:rows.filter(({g,s})=>Math.sign(m.m(g))===Math.sign(s.margin)).length/rows.length,brier:probs.length===rows.length?probs.reduce((a,{g,s})=>a+(m.p(g)-(s.margin>0?1:s.margin<0?0:.5))**2,0)/probs.length:NaN};
}
function renderSummary(){
 const rows=gradeRows(), stats=models.map(m=>modelStats(m,rows)), best=rows.length?stats.reduce((k,s,i)=>s.mae<stats[k].mae?i:k,0):null;
 const covered=rows.filter(({g,s})=>s.margin>=g.constant.intervals['0.8'][0]&&s.margin<=g.constant.intervals['0.8'][1]).length;
 clear($('summary'));$('summary').append(card('Forecasts locked',String(lock.games.length),'All captured before kickoff'),card('Matched final games',String(rows.length),String(lock.games.length-rows.length)+' not graded'),card('Best live MAE',best===null?'—':fmt(stats[best].mae,2),best===null?'Awaiting verified finals':models[best].name),card('Expanded 80% coverage',rows.length?pct(covered/rows.length):'—',rows.length?covered+' / '+rows.length+' within interval':'Awaiting verified finals'));
 clear($('metrics'));
 models.forEach((m,i)=>{const tr=el('tr'),s=stats[i],name=el('td',i===1?'preferred':'');name.append(el('strong','',m.name),el('span','small',m.tag));tr.append(name,el('td','',String(rows.length)),el('td',best===i?'preferred':'',s?fmt(s.mae,2):'—'),el('td','',s?fmt(s.rmse,2):'—'),el('td','',s?pct(s.acc):'—'),el('td','',s?fmt(s.brier,3):'—'));$('metrics').append(tr)});
}
function team(name,id,home){const d=el('div','team'),img=el('img');img.alt='';img.loading='lazy';img.src='https://a.espncdn.com/i/teamlogos/ncaa/500/'+encodeURIComponent(id)+'.png';img.addEventListener('error',()=>img.hidden=true);d.append(img,el('span','',name));if(home)d.append(el('span','home','HOME'));return d}
function pred(g,m){const d=el('td'),v=m.m(g),p=m.p(g);d.append(el('span','pred'+(m===models[1]?' preferred':''),v===0?'Even':(v>0?g.home_name:g.away_name)+' by '+fmt(Math.abs(v))),el('span','prob',Number.isFinite(p)?pct(p)+' home win':'Probability unavailable'));return d}
function bar(g){let t=el('div','spark');const r=g.constant.intervals['0.8'];const pos=v=>Math.max(0,Math.min(100,(v+55)/110*100));let iv=el('div','iv'),zero=el('div','zero'),pt=el('div','point');iv.style.left=pos(r[0])+'%';iv.style.width=(pos(r[1])-pos(r[0]))+'%';pt.style.left=pos(g.margin)+'%';t.append(iv,zero,pt);t.setAttribute('aria-hidden','true');return t}
function details(g,s){const tr=el('tr','details'),td=el('td');td.colSpan=7;const area=el('div','detailgrid');const items=[
 ['Forecast locked',formatTime(lock.locked_utc)+' · baseline '+formatTime(g.baseline.generated_at.replace(' ','T')),'Recorded prediction #'+g.baseline.prediction_id],
 ['Uncertainty','95% home margin: '+g.constant.intervals['0.95'].map(sign).join(' to '),'80% conditional: '+g.conditional.intervals['0.8'].map(sign).join(' to ')],
 ['Input coverage','Projected possessions: '+fmt(g.context.pace),g.availability.verified_teams+'/2 verified availability reports · no adjustment']];
 if(s.grade)items.push(['Absolute margin errors',models.map(m=>m.name+': '+fmt(Math.abs(m.m(g)-s.margin))).join(' · '),'80% interval '+(s.margin>=g.constant.intervals['0.8'][0]&&s.margin<=g.constant.intervals['0.8'][1]?'covered':'missed')]);
 items.forEach(([a,b,c])=>{const d=el('div');d.append(el('strong','',a),textDiv(b),textDiv(c,'small'));area.append(d)});td.append(area);tr.append(td);return tr}
function renderGames(){
 clear($('games'));let rows=lock.games.filter(g=>{const s=calcStatus(g);return (filter==='all'||filter==='cfp'&&cfp.has(g.id)||filter==='final'&&s.grade||filter==='pending'&&!s.grade)&&(!query||(g.home_name+' '+g.away_name).toLowerCase().includes(query))});
 rows.sort((a,b)=>Date.parse(a.kickoff_utc)-Date.parse(b.kickoff_utc));$('count').textContent=rows.length+' of '+lock.games.length+' games';$('empty').hidden=!!rows.length;
 rows.forEach(g=>{let tr=el('tr'),t=el('td'),tms=el('div','teams'),s=calcStatus(g);tms.append(team(g.away_name,g.away,false),team(g.home_name,g.home,true));t.append(tms);let kickoff=el('div','kickoff',formatTime(g.kickoff_utc));if(cfp.has(g.id))kickoff.append(el('span','cfp','CFP'));t.append(kickoff);tr.append(t,...models.map(m=>pred(g,m)));
 let range=el('td'),rr=g.constant.intervals['0.8'];range.append(el('span','range',rr.map(sign).join(' to ')),bar(g));tr.append(range);
 let result=el('td');result.append(el('span','status'+(s.grade?' final':s.warning?' warn':''),s.label));if(s.grade)result.append(el('span','pred',g.home_name+' '+s.h+'–'+s.a),el('span','small',sign(s.margin)+' home margin'));tr.append(result);
 let cell=el('td'),btn=el('button','details-btn',opened.has(g.id)?'−':'+');btn.setAttribute('aria-expanded',String(opened.has(g.id)));btn.setAttribute('aria-label','Forecast details for '+g.away_name+' at '+g.home_name);btn.addEventListener('click',()=>{opened.has(g.id)?opened.delete(g.id):opened.add(g.id);renderGames()});cell.append(btn);tr.append(cell);$('games').append(tr);if(opened.has(g.id))$('games').append(details(g,s));});
}
async function refresh(){
 if(loading||!lock)return;loading=true;$('refresh').disabled=true;$('scorestatus').textContent='Refreshing score ledger…';
 try{const r=await fetch('/api/overview',{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);const data=await r.json();if(!Array.isArray(data.games))throw Error('Invalid game ledger');scores=new Map(data.games.map(s=>[String(s.id),s]));lastUpdate=data.generated_at||null;scoreError='';}
 catch(e){scoreError='Score ledger unavailable. '+(scores.size?'Showing last successfully retrieved scores.':'Locked forecasts remain available.');}
 finally{loading=false;$('refresh').disabled=false;$('scorestatus').textContent=scoreError||(lastUpdate?'Score ledger generated '+formatTime(lastUpdate)+' · automatically refreshes when this page is visible.':'Scores loaded · no source timestamp provided.');renderSummary();renderGames();}
}
async function init(){
 try{const r=await fetch('/research-lock-2026-12-18.json',{cache:'no-store'});if(!r.ok)throw Error('Lock unavailable');lock=await r.json();if(lock.games.length!==36||!lock.games.every(g=>Date.parse(g.kickoff_utc)>Date.parse(lock.locked_utc)))throw Error('Lock validation failed');
 try{const a=await fetch('/research-phase-probabilities.json');if(a.ok){phase=(await a.json()).probabilities||{}}}catch{}
 $('lockmeta').replaceChildren(el('strong','','Forecasts frozen'),textDiv(formatTime(lock.locked_utc)),el('span','','Dec 18 lock · no model promotion'));
 $('filters').addEventListener('click',e=>{const b=e.target.closest('button[data-filter]');if(!b)return;filter=b.dataset.filter;[...$('filters').children].forEach(x=>{x.classList.toggle('selected',x===b);x.setAttribute('aria-pressed',String(x===b))});renderGames()});
 $('search').addEventListener('input',e=>{query=e.target.value.trim().toLowerCase();renderGames()});$('refresh').addEventListener('click',refresh);renderSummary();renderGames();await refresh();setInterval(()=>{if(!document.hidden)refresh()},120000);
 }catch(e){$('lockmeta').textContent='Forecast lock unavailable';$('scorestatus').textContent='Unable to load the frozen research data. Please refresh.';$('scorestatus').classList.add('err');}
}
init();
})();
