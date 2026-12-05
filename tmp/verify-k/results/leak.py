"""Tokens and string literals that appear both in the skill files and in the baseline sources."""
import os, re
S = "./task-manager-api/.claude/skills/refactor-arch/"
B = "./tmp/baseline/"
skill = {}
for d, _, files in os.walk(S):
    for f in files:
        skill[f] = open(os.path.join(d, f), encoding="utf-8").read()
base = {}
for d, dirs, files in os.walk(B):
    dirs[:] = [x for x in dirs if x not in ("node_modules", ".venv", "__pycache__", "instance")]
    for f in files:
        if f.endswith((".py", ".js", ".http", ".md", ".txt")) or f == "package.json":
            base[os.path.relpath(os.path.join(d, f), B)] = open(os.path.join(d, f), encoding="utf-8").read()
tok = re.compile(r"[A-Za-z_][A-Za-z0-9_]{3,}")
btoks = {}
for name, text in base.items():
    for t in set(tok.findall(text)):
        btoks.setdefault(t, set()).add(name.split("/")[0])
stoks = {}
for name, text in skill.items():
    for t in set(tok.findall(text)):
        stoks.setdefault(t, set()).add(name)
common = sorted(t for t in stoks if t in btoks)
print(len(common), "common tokens")
print(" ".join(common))
# string literals in baseline code (>=5 chars) found verbatim in skill
lit = re.compile(r"""(['"`])((?:(?!\1).){5,80})\1""")
alltext = "\n".join(skill.values())
seen = set()
for name, text in base.items():
    if name.endswith(".md"):
        continue
    for m in lit.finditer(text):
        s = m.group(2)
        if s in alltext and s not in seen:
            seen.add(s)
            print("LITERAL", repr(s), "from", name)
# route paths
for name, text in base.items():
    for m in re.finditer(r"['\"](/[a-zA-Z][^'\"\s]*)['\"]", text):
        if m.group(1) in alltext and m.group(1) not in seen:
            seen.add(m.group(1)); print("PATH", m.group(1), name)
# numbers with business meaning
for n in ("10000", "5000", "0.05", "0.02", "997", "497", "28800", "200", "365", "0.25", "5100", "3100"):
    for f, text in skill.items():
        for i, line in enumerate(text.split("\n"), 1):
            if re.search(r"(?<![\w.])" + re.escape(n) + r"(?![\w.])", line):
                print("NUM", n, f, i, line.strip()[:110])
