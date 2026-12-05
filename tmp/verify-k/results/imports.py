import ast, os, re, sys
K = "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/kb/"
for p in ("code-smells-project", "task-manager-api"):
    root = K + p
    local = {n.split(".")[0] for n in os.listdir(root)}
    mods = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in (".venv", "__pycache__")]
        for f in files:
            if f.endswith(".py"):
                tree = ast.parse(open(os.path.join(d, f), encoding="utf-8").read())
                for n in ast.walk(tree):
                    names = []
                    if isinstance(n, ast.Import):
                        names = [a.name for a in n.names]
                    elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                        names = [n.module]
                    for nm in names:
                        top = nm.split(".")[0]
                        if top not in local and top not in sys.stdlib_module_names:
                            mods.setdefault(top, set()).add(os.path.relpath(os.path.join(d, f), root))
    print(p, {k: sorted(v) for k, v in mods.items()})
root = K + "ecommerce-api-legacy/src"
req = {}
for d, dirs, files in os.walk(root):
    for f in files:
        for m in re.findall(r"require\(['\"]([^'\"]+)['\"]\)", open(os.path.join(d, f), encoding="utf-8").read()):
            if not m.startswith("."):
                req.setdefault(m, set()).add(f)
print("node", {k: sorted(v) for k, v in req.items()})
