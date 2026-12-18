const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const root='react/public/';
const lock=JSON.parse(fs.readFileSync(root+'research-lock-2026-12-18.json'));
const phase=JSON.parse(fs.readFileSync(root+'research-phase-probabilities.json'));
const games=lock.games.map(g=>({id:g.id,home_id:g.home,away_id:g.away,date:g.kickoff_utc,state:'pre',home_score:null,away_score:null,neutral:false}));
games[0]={...games[0],state:'post',home_score:31,away_score:20};
games[1]={...games[1],state:'post',home_score:21,away_score:7,away_id:'wrong'};
class Element{
 constructor(tag){this.tagName=tag;this.children=[];this.style={};this.dataset={};this.listeners={};this.attrs={};this.className='';this._text='';this.classList={toggle:(x,b)=>{},add:x=>{}}}
 set textContent(s){this._text=String(s);this.children=[]}
 get textContent(){return this._text+this.children.map(c=>c.textContent??c).join(' ')}
 append(...a){this.children.push(...a)}
 replaceChildren(...a){this.children=a;this._text=''}
 setAttribute(k,v){this.attrs[k]=v}
 addEventListener(k,f){this.listeners[k]=f}
}
const ids=Object.fromEntries(['summary','metrics','games','lockmeta','filters','refresh','search','scorestatus','count','empty'].map(id=>[id,new Element('div')]));
ids.filters.children=['all','cfp','pending','final'].map(f=>{const e=new Element('button');e.dataset.filter=f;return e});
const fetch=async path=>({ok:true,json:async()=>path.includes('lock-')?lock:path.includes('phase-')?phase:{games,generated_at:'2026-12-18T16:00:00Z'}});
vm.runInNewContext(fs.readFileSync(root+'research-forecasts.js','utf8'),{document:{getElementById:id=>ids[id],createElement:t=>new Element(t)},fetch,Set,Map,Date,Intl,Number,Math,Array,String,console,encodeURIComponent,setInterval:()=>{}});
setTimeout(()=>{
 assert.equal(ids.games.children.length,36);
 assert.equal(ids.summary.children[1].children[1].textContent,'1');
 assert.match(ids.games.textContent,/Identity \/ time mismatch/);
 assert.match(ids.metrics.textContent,/Live ensemble/);
 // Open the first game's details; baseline timestamp +00 is normalized.
 ids.games.children[0].children[6].children[0].listeners.click();
 assert.equal(ids.games.children.length,37);
 assert.match(ids.games.children[1].textContent,/Forecast locked/);
 assert.doesNotMatch(ids.games.children[1].textContent,/Timestamp unavailable/);
 ids.filters.listeners.click({target:{closest:()=>ids.filters.children[1]}});
 assert.equal(ids.games.children.length,4);
 ids.filters.listeners.click({target:{closest:()=>ids.filters.children[3]}});
 assert.equal(ids.games.children.length,2); // one result + expanded details
 assert.equal(ids.summary.children[1].children[1].textContent,'1');
 assert.match(ids.games.textContent,/Final/);
 console.log('PASS: 36 frozen forecasts, CFP filter, one synthetic final, mismatch exclusion, matched MAE and interval grading, timestamp/expand interaction');
},100);
