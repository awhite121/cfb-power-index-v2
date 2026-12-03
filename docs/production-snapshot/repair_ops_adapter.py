from pathlib import Path
p=Path('/app/operations_api_patch.py')
s=p.read_text();anchor='tree=ast.parse(s)'
assert s.count(anchor)==1
s=s[:s.index(anchor)]+'''tree=ast.parse(s)
# Enrich the object at the existing JSON serialization boundary.
method=next((n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='send_json'),None)
if method is None:raise RuntimeError('Missing JSON response method')
args=method.args.args
if len(args)<2:raise RuntimeError('Unexpected JSON method signature')
obj=args[1].arg
line=method.body[0].lineno-1
lines=s.splitlines(keepends=True)
indent=' '*(method.body[0].col_offset)
lines.insert(line,indent+"_ops_route=urlparse(self.path)\\n"+indent+"if _ops_route.path=='/api/team': "+obj+"=X.enrich_team("+obj+",parse_qs(_ops_route.query).get('id',[''])[0])\\n")
p.write_text(''.join(lines))
'''
p.write_text(s)
