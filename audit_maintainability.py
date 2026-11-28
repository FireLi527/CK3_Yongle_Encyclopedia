"""Reproducible static inventory; Python branches are not CK3 runtime cost."""
from pathlib import Path
import ast,json,re
from collections import Counter
ROOT=Path(__file__).resolve().parent
files={p.stem:p for p in ROOT.glob('*.py')}
trees={name:ast.parse(p.read_text(encoding='utf-8-sig')) for name,p in files.items()}
def dependencies(tree):
 result=set()
 for n in ast.walk(tree):
  if isinstance(n,ast.Import):result.update(x.name.split('.')[0] for x in n.names)
  elif isinstance(n,ast.ImportFrom) and n.module:result.add(n.module.split('.')[0])
 return result & files.keys()
links={k:dependencies(v) for k,v in trees.items()}
active=set();todo=['build']
while todo:
 name=todo.pop()
 if name in active:continue
 active.add(name);todo.extend(links[name]-active)
generators=[n for n in active if not n.startswith(('test_','check_'))]
functions=[];rows=[]
for name in sorted(active):
 p=files[name];source=p.read_text(encoding='utf-8-sig');tree=trees[name]
 replace_calls=sum(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='replace' for n in ast.walk(tree))
 rows.append({'module':p.name,'lines':len(source.splitlines()),'replace_calls':replace_calls,'local_imports':sorted(links[name]),'top_level_execution':any(isinstance(n,(ast.Expr,ast.For,ast.With,ast.Assert)) and not (isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant)) for n in tree.body)})
 for n in ast.walk(tree):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   branches=sum(isinstance(x,(ast.If,ast.For,ast.While,ast.ExceptHandler,ast.IfExp)) for x in ast.walk(n))
   functions.append({'module':p.name,'function':n.name,'line':n.lineno,'span':n.end_lineno-n.lineno+1,'branch_nodes':branches})
# Enumerate strongly connected import components without third party packages.
index=0;stack=[];indices={};low={};on=set();cycles=[]
def visit(v):
 global index
 indices[v]=low[v]=index;index+=1;stack.append(v);on.add(v)
 for w in links[v]&active:
  if w not in indices:visit(w);low[v]=min(low[v],low[w])
  elif w in on:low[v]=min(low[v],indices[w])
 if low[v]==indices[v]:
  component=[]
  while True:
   w=stack.pop();on.remove(w);component.append(w)
   if w==v:break
  if len(component)>1:cycles.append(sorted(component))
for name in sorted(active):
 if name not in indices:visit(name)
manifest=json.loads((ROOT/'yongle_dadian/yongle_keeper_build.json').read_text(encoding='utf8'))
result={'limits':'Static Python syntax counts, including template strings in line spans; not a runtime performance measurement. Imports inside functions count as dependency edges, not necessarily eager import cycles. Historical scripts excluded from build closure.',
 'python_files':len(files),'build_modules':len(active),'generator_modules':len(generators),'active_python_lines':sum(r['lines'] for r in rows),
 'versioned_operation_scripts':sum(n.startswith(('install_','finalize_','audit_')) for n in files),
 'import_components':cycles,'native_mirrors':sum('yongle' not in Path(p).name for p in manifest['mirrors']),
 'largest_functions':sorted(functions,key=lambda r:r['span'],reverse=True)[:12],
 'most_branches':sorted(functions,key=lambda r:r['branch_nodes'],reverse=True)[:10],
 'module_inventory':rows}
(ROOT/'maintainability-metrics-0.17.2.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:v for k,v in result.items() if k not in ['module_inventory','largest_functions','most_branches']},ensure_ascii=False))
print('Largest:',result['largest_functions'][:5]);print('Most patching:',sorted(rows,key=lambda x:x['replace_calls'],reverse=True)[:4])
