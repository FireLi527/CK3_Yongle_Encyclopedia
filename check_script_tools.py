"""Keep future structural edits on the checked API and parsing in pure tools."""
from pathlib import Path
import ast,json

TOOLS={'script_blocks','script_patch','script_sources'}
UTILITIES={'blocks','block','gate_fields','body','top_scalar','scalar_fields','declaration_prefix','first_block','effective_files','release_roots','replace_once'}

def build_modules(root):
    files={p.stem:p for p in root.glob('*.py')};seen=set();todo=['build'];trees={}
    while todo:
        name=todo.pop()
        if name in seen:continue
        seen.add(name);tree=ast.parse(files[name].read_text(encoding='utf-8-sig'));trees[name]=tree
        for node in ast.walk(tree):
            imported=[a.name.split('.')[0] for a in node.names] if isinstance(node,ast.Import) else [node.module.split('.')[0]] if isinstance(node,ast.ImportFrom) and node.module else []
            todo.extend(n for n in imported if n in files and n not in seen)
    return files,trees


def check_script_tools(root):
    files,trees=build_modules(root)
    allowed=json.loads((root/'formatting-replacements.json').read_text(encoding='utf8'))
    approved={(r['module'],r['ast']) for r in allowed}
    seen=set();checked=0
    for name,tree in trees.items():
        if name in TOOLS:
            for n in ast.walk(tree):
                imports=[a.name.split('.')[0] for a in n.names] if isinstance(n,ast.Import) else [n.module.split('.')[0]] if isinstance(n,ast.ImportFrom) and n.module else []
                assert not any(m in files and m not in TOOLS for m in imports),(name,imports)
        for n in ast.walk(tree):
            if isinstance(n,ast.ImportFrom) and n.module in ('keeper_isolation','painted_knights'):
                assert not (UTILITIES & {a.name for a in n.names}),(name,n.lineno,'Import common utilities directly')
        if name.startswith(('check_','test_')) or name=='script_patch':continue
        for n in ast.walk(tree):
            if not(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('replace','replace_in_block','replace_regex','sub','subn')):continue
            receiver=n.func.value
            if isinstance(receiver,ast.Call) and isinstance(receiver.func,ast.Name) and receiver.func.id=='PatchContext':
                keyword=next((k.value for k in n.keywords if k.arg=='expected'),None)
                values = [keyword.value] if isinstance(keyword,ast.Constant) else []
                if isinstance(keyword,ast.Subscript) and isinstance(keyword.value,ast.Name):
                    definitions=[x.value for x in ast.walk(tree) if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id==keyword.value.id for t in x.targets)]
                    if len(definitions)==1 and isinstance(definitions[0],ast.Dict):
                        values=[v.value for v in definitions[0].values if isinstance(v,ast.Constant)]
                        assert len(values)==len(definitions[0].values)
                minimum=0 if n.func.attr=='replace_regex' else 1
                assert values and all(type(v) is int and v>=minimum for v in values),(name,n.lineno,'Explicit match count or literal count table required')
                checked+=1
            else:
                key=(files[name].name,ast.dump(n,include_attributes=False))
                assert key in approved,(name,n.lineno,'Use PatchContext for structural edits')
                seen.add(key)
    assert seen==approved, 'Remove obsolete formatting exemptions: '+str(approved-seen)
    return {'checked_replacement_sites':checked,'approved_formatting_or_comparison_sites':len(seen),'pure_tool_modules':len(TOOLS),'business_utility_imports':0}
