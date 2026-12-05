"""Unused imports, unused top-level defs, print(), builtin shadowing, bare/broad except, per py project."""
import ast, os, sys, re
root = sys.argv[1]
files = []
for d, dn, fn in os.walk(root):
    dn[:] = [x for x in dn if x not in (".venv", "node_modules", "__pycache__", ".claude", "instance", ".git")]
    for f in fn:
        if f.endswith(".py"):
            files.append(os.path.join(d, f))
alltext = {f: open(f, encoding="utf-8").read() for f in files}
joined = "\n".join(alltext.values())
BUILT = {"id", "type", "list", "dict", "input", "filter", "format", "str", "int", "max", "min", "sum", "all", "any", "next", "hash", "object", "len"}
for f, src in sorted(alltext.items()):
    tree = ast.parse(src)
    rel = os.path.relpath(f, root)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.value.id for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                nm = (a.asname or a.name).split(".")[0]
                if nm not in names and nm != "*":
                    print(f"UNUSED-IMPORT {rel}:{n.lineno} {nm}")
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print":
            print(f"PRINT {rel}:{n.lineno}")
        if isinstance(n, ast.ExceptHandler) and (n.type is None or (isinstance(n.type, ast.Name) and n.type.id in ("Exception", "BaseException"))):
            print(f"BROAD-EXCEPT {rel}:{n.lineno}")
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for a in n.args.args + n.args.kwonlyargs:
                if a.arg in BUILT:
                    print(f"SHADOW-ARG {rel}:{n.lineno} {n.name}({a.arg})")
            if len(n.body) and (n.end_lineno - n.lineno) > 50:
                print(f"LONG-FUNC {rel}:{n.lineno} {n.name} {n.end_lineno - n.lineno} lines")
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name) and t.id in BUILT:
                    print(f"SHADOW-VAR {rel}:{n.lineno} {t.id}")
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            if len(re.findall(r"\b" + re.escape(n.name) + r"\b", joined)) < 2:
                print(f"UNREFERENCED {rel}:{n.lineno} {n.name}")
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name) and len(re.findall(r"\b" + re.escape(t.id) + r"\b", joined)) < 2:
                    print(f"UNREFERENCED-CONST {rel}:{n.lineno} {t.id}")
    for i, line in enumerate(src.splitlines(), 1):
        if re.search(r"utcnow\(|\.query\.get\(|execute\(.*(%|\+|f\")", line):
            print(f"SIGNAL {rel}:{i} {line.strip()[:110]}")
print("files:", len(files), "lines:", sum(s.count("\n") for s in alltext.values()))
