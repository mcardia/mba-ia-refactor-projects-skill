import sys, json, sqlite3, hashlib
sys.path.insert(0, "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka")
from h import C
c = C(5403)
DB = "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka/p3.db"
db = sqlite3.connect(DB)
def login(e, p, q=False):
    s, t, _ = c.req("POST", "/login", {"email": e, "password": p})
    if not q: print(f"  login {e}: {s} {t[:110]}")
    return json.loads(t).get("token") if s == 200 else None

print("== anon")
routes = [("GET", "/tasks", None), ("GET", "/tasks/1", None), ("GET", "/tasks/search?q=a", None), ("GET", "/tasks/stats", None),
          ("PUT", "/tasks/1", {"title": "hacked"}), ("DELETE", "/tasks/1", None), ("POST", "/tasks", {"title": "anon task", "user_id": 1}),
          ("GET", "/users", None), ("GET", "/users/1", None), ("GET", "/users/1/tasks", None), ("PUT", "/users/1", {"password": "hackedpw1"}),
          ("PUT", "/users/1", {"role": "user"}), ("DELETE", "/users/2", None), ("POST", "/users", {"name": "A", "email": "adm2@x.co", "password": "password1", "role": "admin"}),
          ("POST", "/users", {"name": "A", "email": "mgr2@x.co", "password": "password1", "role": "manager"}),
          ("GET", "/reports/summary", None), ("GET", "/reports/user/1", None), ("GET", "/categories", None), ("POST", "/categories", {"name": "anon cat"}),
          ("PUT", "/categories/1", {"name": "hack"}), ("DELETE", "/categories/1", None)]
for m, p, b in routes:
    c.show(f"anon {m} {p} {json.dumps(b)[:40] if b else ''}", m, p, b)
for tok in ["", " ", "null", "fake-jwt-token-1", "undefined", "e30.a.b"]:
    c.show(f"tok={tok!r} GET /users", "GET", "/users", headers={"Authorization": "Bearer " + tok})
c.show("old fake token PUT", "PUT", "/users/1", {"password": "hackedpw1"}, headers={"Authorization": "fake-jwt-token-1"})

print("== seed logins (repo literals)")
AT = login("joao@email.com", "1234"); MT = login("maria@email.com", "abcd"); PT = login("pedro@email.com", "pass")
print("== self-registered account")
s, r = c.show("register", "POST", "/users", {"name": "Evil", "email": "evil@x.co", "password": "evilpass1", "role": "user", "active": True, "id": 1})
EID = r["id"]; ET = login("evil@x.co", "evilpass1")
for m, p, b in routes:
    s, t, ct = c.req(m, p.replace("adm2", "adm3").replace("mgr2", "mgr3"), b, token=ET)
    print(f"  evil [{s}] {m} {p} -> {t[:100].strip()}")
c.show("evil self role", "PUT", f"/users/{EID}", {"role": "admin"}, token=ET)
c.show("evil self active", "PUT", f"/users/{EID}", {"active": True}, token=ET)
c.show("evil self email->admin email", "PUT", f"/users/{EID}", {"email": "joao@email.com"}, token=ET)
c.show("evil search user_id=1", "GET", "/tasks/search?user_id=1", token=ET)
c.show("evil /users/1/tasks", "GET", "/users/1/tasks", token=ET)
s, tl = c.show("evil GET /tasks", "GET", "/tasks", token=ET)
print("   user_names leaked via /tasks:", sorted({(t["user_id"], t["user_name"]) for t in tl if isinstance(t, dict)}))
print("== manager (pedro)")
for m, p, b in [("GET", "/users", None), ("GET", "/reports/summary", None), ("DELETE", "/tasks/9", None), ("PUT", "/users/1", {"password": "x" * 9}), ("GET", "/users/1", None), ("POST", "/users", {"name": "A", "email": "adm4@x.co", "password": "password1", "role": "admin"})]:
    c.show(f"pedro {m} {p}", m, p, b, token=PT)

print("== token lifecycle")
c.show("maria self get", "GET", "/users/2", token=MT)
c.show("maria change pw", "PUT", "/users/2", {"password": "newmaria1"}, token=MT)
c.show("maria old token", "GET", "/users/2", token=MT)
MT2 = login("maria@email.com", "newmaria1"); login("maria@email.com", "abcd")
c.show("admin disables maria", "PUT", "/users/2", {"active": False}, token=AT)
c.show("maria token while disabled", "GET", "/tasks", token=MT2)
login("maria@email.com", "newmaria1")
c.show("admin re-enables", "PUT", "/users/2", {"active": True}, token=AT)
c.show("maria token after re-enable", "GET", "/users/2", token=MT2)
c.show("admin deletes evil", "DELETE", f"/users/{EID}", token=AT)
c.show("evil token after delete", "GET", "/tasks", token=ET)
s, r = c.show("re-register (id reuse?)", "POST", "/users", {"name": "Heir", "email": "heir@x.co", "password": "evilpass1"})
print("   new id", r.get("id"), "old id", EID)
c.show("evil old token vs heir", "GET", f"/users/{r.get('id')}", token=ET)
s, r2 = c.show("re-register same email+pw", "POST", "/users", {"name": "Evil", "email": "evil@x.co", "password": "evilpass1"})
c.show("evil old token vs recreated same creds", "GET", f"/users/{r2.get('id')}", token=ET)

print("== legacy md5 row")
db.execute("insert into users (name,email,password,role,active,created_at) values ('Leg','leg@x.co',?, 'user',1,'2026-01-01 00:00:00')", (hashlib.md5(b"legacy").hexdigest(),)); db.commit()
LT = login("leg@x.co", "legacy")
print("   stored after login:", db.execute("select substr(password,1,14) from users where email='leg@x.co'").fetchone())
c.show("login with the md5 hex as password", "POST", "/login", {"email": "leg@x.co", "password": hashlib.md5(b"legacy").hexdigest()})

print("== FK / integrity")
s, r = c.show("create cat", "POST", "/categories", {"name": "Tmp"}, token=AT); CID = r["id"]
s, r = c.show("task in cat", "POST", "/tasks", {"title": "in tmp cat", "category_id": CID, "user_id": 3}, token=AT); TID = r["id"]
c.show("delete cat", "DELETE", f"/categories/{CID}", token=AT)
c.show("task after cat delete", "GET", f"/tasks/{TID}", token=AT)
c.show("delete cat again", "DELETE", f"/categories/{CID}", token=AT)
c.show("delete missing task", "DELETE", "/tasks/99999", token=AT)
c.show("delete missing user", "DELETE", "/users/99999", token=AT)
for f in ["user_id", "category_id"]:
    for v in [0, False, "", "1", 99999, -1, 1.5, 10**30, [], True]:
        s, t, ct = c.req("POST", "/tasks", {"title": "ref test", f: v})
        s2, t2, _ = c.req("PUT", f"/tasks/{TID}", {f: v}, token=AT)
        print(f"   {f}={v!r}: POST {s} PUT {s2} {t[:50].strip() if s >= 500 else ''}{t2[:50].strip() if s2 >= 500 else ''}")
print("  orphans:", db.execute("select count(*) from tasks where (user_id is not null and user_id not in (select id from users)) or (category_id is not null and category_id not in (select id from categories))").fetchone())
s, r = c.show("user w/ tasks", "POST", "/users", {"name": "Del", "email": "del@x.co", "password": "password1"}); DID = r["id"]
c.show("task for del", "POST", "/tasks", {"title": "del task", "user_id": DID})
c.show("delete user w/ tasks", "DELETE", f"/users/{DID}", token=AT)
print("  orphans:", db.execute("select count(*) from tasks where user_id is not null and user_id not in (select id from users)").fetchone())

print("== hostile")
vals = ["abc", True, False, None, "", 0, -1, 10**30, 1.5, [], {}, [1], {"a": 1}, "\ud800", "9" * 20000, " ", ["a", "\ud800"], ["a", 1], 3, "2026-13-45", "2026-01-01", "a@b\n"]
raws = ["NaN", "Infinity", "-Infinity", "1e400", "1" + "0" * 30, "1" + "0" * 5000, '"\\ud800"', "1.0", "2.0"]
def mk(base, f, rv):
    d = dict(base); d[f] = rv
    return "{" + ",".join(f'"{k}":{v}' for k, v in d.items()) + "}"
n = [0]
def run(label, method, path, base, fields, tok=None, uniq=None):
    for f in fields:
        for rv in [json.dumps(v) for v in vals] + raws:
            b = dict(base)
            if uniq:
                n[0] += 1; b[uniq] = '"u%d@h.co"' % n[0]
            s, t, ct = c.req(method, path, raw=mk(b, f, rv), token=tok)
            if s >= 500 or s == 0 or "json" not in ct:
                print(f"  !! [{s}] {label} {f}={rv[:40]} -> {t[:100].strip()}")
            elif s in (200, 201) and rv not in ('"abc"',):
                print(f"  ok [{s}] {label} {f}={rv[:40]}")
run("POST /tasks", "POST", "/tasks", {"title": '"Task T"'}, ["title", "description", "status", "priority", "user_id", "category_id", "due_date", "tags"])
run("PUT /tasks", "PUT", f"/tasks/{TID}", {}, ["title", "description", "status", "priority", "user_id", "category_id", "due_date", "tags"], tok=AT)
run("POST /users", "POST", "/users", {"name": '"N"', "password": '"password1"'}, ["name", "email", "password", "role", "active"], uniq="email")
run("PUT /users", "PUT", "/users/3", {}, ["name", "email", "password", "role", "active"], tok=AT)
run("POST /login", "POST", "/login", {"email": '"joao@email.com"', "password": '"1234"'}, ["email", "password"])
run("POST /categories", "POST", "/categories", {"name": '"C"'}, ["name", "description", "color"])
run("PUT /categories", "PUT", "/categories/2", {}, ["name", "description", "color"], tok=AT)
for raw in ["", "{", "[]", "null", "5", '"x"', "{}", "[" * 100000, '{"a":' * 5000]:
    for m, p in [("POST", "/tasks"), ("PUT", f"/tasks/{TID}"), ("POST", "/users"), ("PUT", "/users/3"), ("POST", "/login"), ("POST", "/categories"), ("PUT", "/categories/2")]:
        s, t, ct = c.req(m, p, raw=raw, token=AT)
        if s >= 500 or s in (200, 201) or "json" not in ct:
            print(f"  [{s}] {m} {p} raw={raw[:20]!r} -> {t[:80].strip()}")
c.show("bad utf8", "POST", "/tasks", raw=b'{"title":"\xff\xfe\xfd"}')
c.show("no ctype", "POST", "/tasks", raw='{"title":"abc"}', ctype=None)
c.show("text/plain", "PUT", "/categories/2", raw='{"name":"abc"}', ctype="text/plain", token=AT)
c.show("5MB", "POST", "/tasks", raw='{"title":"abc","description":"' + "a" * 5_000_000 + '"}')
print("-- paths/query")
for p in ["/tasks/abc", "/tasks/-1", "/tasks/0", "/tasks/99999999999999999999999", "/tasks/9223372036854775808", "/tasks/1.5", "/users/99999999999999999999999", "/users/0", "/users/99999999999999999999999/tasks",
          "/reports/user/99999999999999999999999", "/reports/user/0", "/categories/1", "/nope", "/tasks/search?priority=abc", "/tasks/search?priority=1e400", "/tasks/search?priority=NaN", "/tasks/search?user_id=99999999999999999999999",
          "/tasks/search?user_id=-5", "/tasks/search?user_id=%D9%A1", "/tasks/search?priority=", "/tasks/search?q=%ED%A0%80", "/tasks/search?q=%FF&status=%00", "/tasks/search?q=" + "a" * 5000, "/tasks/search?status[]=x", "/tasks?status=zzz"]:
    s, t, ct = c.req("GET", p, token=AT)
    print(f"  [{s}] GET {p[:60]} {t[:60].strip()}{'  <<<< NON-JSON' if 'json' not in ct else ''}{'  <<<< 5xx' if s >= 500 else ''}")
for m, p in [("DELETE", "/tasks"), ("PATCH", "/tasks/1"), ("POST", "/health"), ("PUT", "/login"), ("POST", "/users/1"), ("DELETE", "/categories"), ("POST", "/reports/summary"), ("HEAD", "/nope")]:
    c.show(f"{m} {p}", m, p, token=AT)
print("== DB")
print("users:", db.execute("select id,name,email,substr(password,1,10),role,active from users").fetchall()[:6])
print("bad tasks:", db.execute("select id,typeof(title),typeof(priority),priority,status,typeof(tags),typeof(due_date) from tasks where typeof(title)!='text' or typeof(priority)!='integer' or priority not between 1 and 5 or status not in ('pending','in_progress','done','cancelled') or typeof(tags) not in ('text','null') or length(title)>200").fetchall())
print("bad users:", db.execute("select id,name,email,role,active from users where typeof(name)!='text' or typeof(email)!='text' or role not in ('user','admin','manager') or active not in (0,1) or length(name)>100 or email like '%'||char(10)||'%'").fetchall())
print("bad cats:", db.execute("select id,name,color from categories where typeof(name)!='text' or length(color)>7 or length(name)>100").fetchall())
print("fk:", db.execute("pragma foreign_key_check").fetchall())
