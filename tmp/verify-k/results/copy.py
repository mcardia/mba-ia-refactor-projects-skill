import shutil, os
SRC = "./"
DST = "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/kb/"
ign = shutil.ignore_patterns(".venv", "node_modules", "__pycache__", "*.db", ".claude", "instance")
for p in ("code-smells-project", "ecommerce-api-legacy", "task-manager-api"):
    d = DST + p
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(SRC + p, d, ignore=ign)
    for root, dirs, files in os.walk(d):
        for f in files:
            print(os.path.relpath(os.path.join(root, f), DST))
