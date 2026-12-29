# Lists the definitions Python's ast finds, as path:line:name, to compare with `blood-map --tags`.
# Usage: git -C repo ls-files '*.py' | python python_defs.py repo
import ast,sys,os,warnings
warnings.simplefilter("ignore")
root=sys.argv[1]
def walk(body,rel,out):
    for n in body:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): out.add(f"{rel}:{n.lineno}:{n.name}")
        elif isinstance(n,ast.ClassDef): out.add(f"{rel}:{n.lineno}:{n.name}"); walk(n.body,rel,out)
        else:
            for f in ("body","orelse","finalbody"): walk(getattr(n,f,[]) or [],rel,out)
            for h in getattr(n,"handlers",[]): walk(h.body,rel,out)
for line in sys.stdin:
    rel=line.strip()
    try: t=ast.parse(open(os.path.join(root,rel),'rb').read())
    except Exception as e: print("SKIP",rel,file=sys.stderr); continue
    o=set(); walk(t.body,rel,o)
    for x in sorted(o): print(x)
