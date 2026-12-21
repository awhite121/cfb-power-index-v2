from pathlib import Path
import sys, re, hashlib
if len(sys.argv)!=3:
    raise SystemExit('usage: patch_index.py original-index.html output-index.html')
source=Path(sys.argv[1]).read_text()
if "cfb_web_snapshots" in source:
    raise SystemExit("already patched")
key=re.search(r"apikey:'(sb_publishable_[A-Za-z0-9_-]+)'",source)
if not key:raise SystemExit('public key not found')
js=Path(__file__).with_name('browser.js').read_text().replace('__SUPABASE_PUBLISHABLE_KEY__',key.group(1))
anchor='<script type="module" src="/src.jsx">'
assert source.count(anchor)==1
output=source.replace(anchor,'<script>\n'+js+'\n</script>'+anchor)
Path(sys.argv[2]).write_text(output)
print('index SHA1',hashlib.sha1(output.encode()).hexdigest())
