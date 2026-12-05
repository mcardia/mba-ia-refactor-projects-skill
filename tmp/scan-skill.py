#!/usr/bin/env python3
"""List tokens that the skill text shares with the original source of the three target projects.

usage: scan_skill.py <repo-root>
Tokens: identifiers (4+ chars), string-literal contents, route paths and numeric literals taken from
the original projects (tmp/baseline). Generic programming vocabulary is filtered by requiring that a
token is NOT in a small stoplist; the rest is printed with where it occurs in the skill.
"""
import keyword
import os
import re
import sys

ROOT = sys.argv[1]
BASE = os.path.join(ROOT, "tmp", "baseline")
SKILL = os.path.join(ROOT, "task-manager-api", ".claude", "skills", "refactor-arch")
PROJECTS = ["code-smells-project", "ecommerce-api-legacy", "task-manager-api"]

STOP = set(keyword.kwlist) | set("""
self this function return const require module exports import from class async await true false none null
undefined request response json data error errors message status code body params query args kwargs
name email password role user users admin token config settings debug host port secret key value values
result results item items list dict string number int float bool index length count total price amount
route routes app api http get post put delete patch methods method path url headers header content type
application server listen express flask jsonify blueprint router model models controller controllers
service services util utils helper helpers database connection cursor execute commit rollback session
select insert update where values table create exists primary integer text real default null not and or
print console log logger info warning debug exception try except catch finally raise throw new date time
datetime created updated active description title category categories task tasks product order orders
payment course enrollment valid invalid required missing found success created deleted updated
open read write close file line lines join split strip lower upper format replace append extend keys
len range str isinstance else elif while for with pass break continue lambda yield global def then
callback next err res req rows row fetchone fetchall lastrowid changes run all each prepare finalize
test tests main init name __name__ __main__ environ env getenv process hashlib md5 sha256 crypto random
filter first limit offset order_by desc asc group sum avg max min like between join left inner outer
sqlite sqlite3 sqlalchemy cors origins content-type localhost 0.0.0.0 127.0.0.1 5000 3000 200 201 400
401 403 404 409 500 100 1000 3600 utf-8 utf8 hex base64 bearer authorization string(100) nullable unique
column foreignkey relationship backref lazy db.model db.session to_dict from_dict getattr setattr
""".split())

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]{3,}")
STRING = re.compile(r"""(['"`])((?:(?!\1)[^\\\n]|\\.){3,80})\1""")
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])")


def read(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def project_tokens():
    owners = {}
    for project in PROJECTS:
        for folder, _dirs, files in os.walk(os.path.join(BASE, project)):
            if ".claude" in folder or "node_modules" in folder:
                continue
            for name in files:
                if not name.endswith((".py", ".js")):
                    continue
                text = read(os.path.join(folder, name))
                found = set(IDENT.findall(text)) | set(NUMBER.findall(text))
                found |= {match[1] for match in STRING.findall(text)}
                for token in found:
                    owners.setdefault(token, set()).add(project)
    return owners


def main():
    owners = project_tokens()
    skill_files = [os.path.join(SKILL, "SKILL.md")]
    skill_files += sorted(os.path.join(SKILL, "references", n) for n in os.listdir(os.path.join(SKILL, "references")))
    hits = {}
    for path in skill_files:
        short = os.path.relpath(path, SKILL)
        for number, line in enumerate(read(path).split("\n"), 1):
            line_tokens = set(IDENT.findall(line)) | set(NUMBER.findall(line))
            line_tokens |= {match[1] for match in STRING.findall(line)}
            for token in line_tokens:
                if token in owners and token.lower() not in STOP and len(token) > 1:
                    hits.setdefault(token, []).append(f"{short}:{number}")
    for token in sorted(hits, key=lambda t: (len(hits[t]), t)):
        where = hits[token]
        projects = ",".join(sorted(p.split("-")[0] for p in owners[token]))
        print(f"{token!r:40} [{projects}] x{len(where)}  {' '.join(where[:6])}")
    print(f"{len(hits)} shared tokens")


if __name__ == "__main__":
    main()
