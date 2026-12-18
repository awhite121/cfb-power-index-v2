"""Package exact frozen research UI into the one HTML file the deployed Dockerfile copies."""
import json,hashlib
from pathlib import Path
root=Path('react');p=root/'public'
lock=(p/'research-lock-2026-12-18.json').read_text()
assert hashlib.sha256(lock.encode()).hexdigest()=='545c4766ccecdb7eb636af60e982c38cb69c5096825b25392e696c468c6ff3a7'
phase=(p/'research-phase-probabilities.json').read_text()
js=(p/'research-forecasts.js').read_text()
js=js.replace("const r=await fetch('/research-lock-2026-12-18.json',{cache:'no-store'});if(!r.ok)throw Error('Lock unavailable');lock=await r.json();","lock=JSON.parse(document.getElementById('locked-data').textContent);")
js=js.replace("try{const a=await fetch('/research-phase-probabilities.json');if(a.ok){phase=(await a.json()).probabilities||{}}}catch{}","try{phase=JSON.parse(document.getElementById('phase-data').textContent).probabilities||{}}catch{}")
assert "fetch('/research-lock-" not in js
css=(p/'research-forecasts.css').read_text()
lab=(p/'research-forecasts.html').read_text()
lab=lab.replace('<link rel="stylesheet" href="/research-forecasts.css">','<base target="_top"><style>'+css+'</style>')
lab=lab.replace('<script defer src="/research-forecasts.js"></script>','')
lab=lab.replace('href="/research-lock-2026-12-18.json"','href="https://github.com/awhite121/cfb-power-index-v2/blob/a36abe7c602b88c5160ffbd7e1c63ae435030ce3/ml/schedule_strength_research/prospective_lock_2026-12-18.json"')
lab=lab.replace('</body>', '<script type="application/json" id="locked-data">'+lock+'</script><script type="application/json" id="phase-data">'+phase+'</script><script>'+js+'</script></body>')
# Escaping every less-than character in the JS string prevents HTML parser closing the outer script.
payload=json.dumps(lab,ensure_ascii=True).replace('<','\\u003c')
nav=(p/'research-nav.js').read_text().replace("padding:inherit;","padding:0px 1px;font-size:13px;")
orig='<!doctype html><html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/><meta name="theme-color" content="#101418"/><title>CFB Power Index | College Football Intelligence</title></head><body><div id="root"></div><script type="module" src="/src.jsx"></script>'
outer='''<script>
(function(){
 if(location.pathname==='/research-forecasts.html'){
  document.title='Forecast Lab | CFB Index';
  document.getElementById('root').style.setProperty('display','none','important');
  var style=document.createElement('style');
  style.textContent='html,body{margin:0!important;padding:0!important;overflow:hidden!important;background:#131719!important}body>iframe#forecast-lab-frame{display:block;position:fixed;inset:0;width:100%;height:100%;border:0;z-index:2147483647}';
  document.head.append(style);
  var frame=document.createElement('iframe');frame.id='forecast-lab-frame';frame.title='Forecast Lab — locked research forecasts';frame.srcdoc='''
outer+=payload+";document.body.append(frame);\n } else {\n"+nav+"\n }\n})();\n</script>"
index=orig+outer+'</body></html>'
(root/'index.html').write_text(index)
Path('embedded-lab.html').write_text(lab)
Path('inline-lab-test.js').write_text(outer.replace('<script>','',1).rsplit('</script>',1)[0])
Path('embedded-lab-test.js').write_text(js)
print('Bundled bytes',len(index.encode()),'lock bytes',len(lock.encode()))
