import sys, json
sys.path.insert(0, "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka")
from h import C
old, new = C(5413), C(5403)
s, t, _ = new.req("POST", "/login", {"email": "joao@email.com", "password": "1234"})
AT = json.loads(t)["token"]
L = "x"
reqs = []
def add(m, p, b=None, raw=None, ctype="application/json"):
    reqs.append((m, p, b, raw, ctype))
# reads
for p in ["/", "/health", "/tasks", "/tasks/1", "/tasks/search", "/tasks/search?q=bug", "/tasks/search?status=pending&priority=1&user_id=1", "/tasks/search?priority=0", "/tasks/search?priority=-1",
          "/tasks/search?user_id=0", "/tasks/search?priority=%201", "/tasks/search?priority=1%20", "/tasks/search?priority=%2B1", "/tasks/search?priority=1_0", "/tasks/search?status=zzz", "/tasks/search?q=%25",
          "/tasks/stats", "/users", "/users/1", "/users/1/tasks", "/reports/summary", "/reports/user/1", "/categories", "/tasks?x=1", "/tasks/", "/users/"]:
    add("GET", p)
# task create variants
T = {"title": "Diff task"}
for extra in [{}, {"description": None}, {"description": 5}, {"description": ["a"]}, {"description": "d" * 9000}, {"status": "done"}, {"priority": 1}, {"priority": 5}, {"priority": 2.0}, {"priority": "3"}, {"priority": None},
              {"user_id": 1}, {"user_id": "1"}, {"user_id": 1.0}, {"user_id": None}, {"user_id": 0}, {"user_id": False}, {"user_id": ""}, {"category_id": 1}, {"category_id": "1"}, {"category_id": 0}, {"category_id": ""},
              {"due_date": "2026-12-31"}, {"due_date": "2026-12-31 "}, {"due_date": ""}, {"due_date": None}, {"due_date": 0}, {"due_date": "2026-2-3"}, {"tags": ["a", "b"]}, {"tags": "a,b"}, {"tags": []}, {"tags": ""}, {"tags": None},
              {"tags": [1, 2]}, {"tags": 5}, {"tags": {"a": 1}}, {"tags": ["a" * 300, "b" * 300]}, {"status": None}, {"title": "abc"}, {"title": "   "}, {"title": " ab "}, {"title": "t" * 200}, {"unknown": 1}, {"id": 999}]:
    add("POST", "/tasks", dict(T, **extra))
for body in [{"title": "Upd title"}, {"description": None}, {"description": ""}, {"description": 5}, {"status": "done"}, {"status": "pending"}, {"priority": 4}, {"priority": 2.0}, {"priority": None}, {"user_id": 2}, {"user_id": None}, {"user_id": "2"}, {"user_id": 0}, {"user_id": ""},
             {"category_id": 2}, {"category_id": None}, {"category_id": 0}, {"category_id": "2"}, {"due_date": "2026-12-31"}, {"due_date": None}, {"due_date": ""}, {"tags": ["x"]}, {"tags": "x,y"}, {"tags": None}, {"tags": []}, {"tags": [1]}, {"tags": 7}, {"unknown": 1}, {"title": "abc", "status": "in_progress"},
             {"title": None}, {"status": None}, {"created_at": "x"}, {"id": 5}]:
    add("PUT", "/tasks/10", body)
n = 0
U = {"name": "Diff User", "password": "password1"}
for extra in [{}, {"password": "1234"}, {"password": "12345678"}, {"password": "1234567"}, {"password": " " * 8}, {"password": "p" * 200}, {"password": "p" * 300}, {"role": "user"}, {"role": "manager"}, {"role": "admin"}, {"role": None}, {"role": ""}, {"active": False}, {"name": " "}, {"name": "n" * 100},
              {"name": 5}, {"name": ["a"]}, {"email": "A.B+c@Ex-ample.com"}, {"email": "a@b"}, {"email": "a@b.c"}, {"email": "a@b_c.com"}, {"email": "ä@b.com"}, {"email": "a@b.com "}, {"email": "a" * 140 + "@b.com"}, {"unknown": 1}]:
    n += 1
    b = dict(U, email=f"diff{n}@x.co"); b.update(extra)
    add("POST", "/users", b)
for body in [{"name": "Pedro O"}, {"name": " "}, {"name": ""}, {"name": None}, {"email": "pedro@email.com"}, {"email": "pedro2@email.com"}, {"email": "pedro@email.com"}, {"password": "pass"}, {"password": "passpass"}, {"password": "pass"}, {"role": "manager"}, {"role": "user"}, {"role": "manager"}, {"active": True}, {"active": 1}, {"active": "true"}, {"active": None}, {"active": 0}, {"active": True}, {"unknown": 1}, {"name": 5}]:
    add("PUT", "/users/3", body)
for body in [{"email": "maria@email.com", "password": "abcd"}, {"email": "MARIA@email.com", "password": "abcd"}, {"email": " maria@email.com", "password": "abcd"}, {"email": "maria@email.com", "password": "abcd", "x": 1}]:
    add("POST", "/login", body)
for body in [{"name": "DiffCat"}, {"name": "DiffCat", "description": None}, {"name": "DiffCat", "description": 5}, {"name": "DiffCat", "color": "#fff"}, {"name": "DiffCat", "color": "#ffffff"}, {"name": "DiffCat", "color": "#fffffff"}, {"name": "DiffCat", "color": None}, {"name": "DiffCat", "color": 5},
             {"name": "DiffCat", "color": ""}, {"name": "c" * 100}, {"name": "c" * 101}, {"name": " "}, {"name": 5}, {"name": "DiffCat", "description": "d" * 300}, {"name": "DiffCat", "description": "d" * 301}, {"name": "DiffCat", "x": 1}]:
    add("POST", "/categories", body)
for body in [{}, {"name": "Bug2"}, {"name": ""}, {"name": None}, {"name": " "}, {"description": None}, {"description": ""}, {"color": "#000"}, {"color": None}, {"color": ""}, {"x": 1}, {"name": 5}, {"description": 5}, {"color": 5}]:
    add("PUT", "/categories/4", body)
for raw, ct in [('{"title":"raw task"}', "application/json; charset=utf-8"), ('{"title":"raw task"}', "application/JSON"), ('{"title":"raw task"}', "application/vnd.api+json"), ('{"title":"raw task", "priority": 3.0}', "application/json"),
                ('{"title":"raw task","priority":1e0}', "application/json"), ('{"title":"raw\\u0000task"}', "application/json"), ('﻿{"title":"bom task"}', "application/json"), ('{"title":"dup","title":"dup key"}', "application/json"), (' {"title":"ws task"} \n', "application/json")]:
    add("POST", "/tasks", None, raw, ct)
add("PUT", "/categories/4", None, "[]", "application/json")
add("PUT", "/categories/4", None, "null", "application/json")
add("DELETE", "/tasks/9"); add("DELETE", "/categories/3"); add("DELETE", "/users/2"); add("GET", "/reports/user/3"); add("GET", "/users/3/tasks"); add("GET", "/tasks"); add("GET", "/reports/summary")
for m, p, b, raw, ct in reqs:
    so, to, _ = old.req(m, p, b, raw=raw, ctype=ct)
    sn, tn, _ = new.req(m, p, b, raw=raw, ctype=ct, token=AT)
    mark = ""
    if 200 <= so < 300 and not 200 <= sn < 300: mark = "REGRESSION?"
    elif so < 500 and sn >= 500: mark = "NEW-5xx"
    elif so != sn: mark = "diff"
    elif 200 <= so < 300 and m == "GET":
        try:
            jo, jn = json.loads(to), json.loads(tn)
            ko = set(jo[0].keys()) if isinstance(jo, list) and jo else set(jo.keys()) if isinstance(jo, dict) else set()
            kn = set(jn[0].keys()) if isinstance(jn, list) and jn else set(jn.keys()) if isinstance(jn, dict) else set()
            if ko != kn: mark = f"KEYS -{sorted(ko - kn)} +{sorted(kn - ko)}"
            elif isinstance(jo, list) and len(jo) != len(jn): mark = f"LEN {len(jo)} vs {len(jn)}"
        except Exception: pass
    if mark:
        d = raw if raw is not None else json.dumps(b)
        print(f"{mark:12} {m} {p} {str(d)[:70]} | old {so} {to[:60].strip()!r} | new {sn} {tn[:70].strip()!r}")
print("done", len(reqs))
