import sys, json, threading, sqlite3
sys.path.insert(0, "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka")
from h import C
c = C(5402)
mode = sys.argv[1]
DB = sys.argv[2]
TOK = "tok-ka-123"
A = {"X-Admin-Token": TOK}
if mode == "unset":
    for hd in [{}, {"X-Admin-Token": ""}, {"X-Admin-Token": "undefined"}, {"X-Admin-Token": "replace-with-a-long-random-token"}, {"Authorization": "Bearer x"}]:
        c.show(f"unset report {hd}", "GET", "/api/admin/financial-report", headers=hd)
        c.show(f"unset delete {hd}", "DELETE", "/api/users/1", headers=hd)
    c.show("checkout ok new", "POST", "/api/checkout", {"usr": "A", "eml": "a@a.co", "pwd": "pw", "c_id": 1, "card": "4111111111111111"})
    sys.exit()

print("== admin guard")
for hd in [{}, {"X-Admin-Token": ""}, {"X-Admin-Token": "undefined"}, {"X-Admin-Token": TOK + "x"}, {"X-Admin-Token": TOK[:-1]}, {"Authorization": "Bearer " + TOK}, {"X-Admin-Token": "replace-with-a-long-random-token"}]:
    c.show(f"report {hd}", "GET", "/api/admin/financial-report", headers=hd)
    c.show(f"delete {hd}", "DELETE", "/api/users/1", headers=hd)
c.show("report ?token", "GET", "/api/admin/financial-report?token=" + TOK + "&X-Admin-Token=" + TOK)
c.show("report CASE path", "GET", "/API/ADMIN/FINANCIAL-REPORT/")
c.show("delete CASE path", "DELETE", "/API/USERS/1/")
c.show("report ok", "GET", "/api/admin/financial-report", headers=A)

print("== checkout existing account")
base = {"usr": "X", "eml": "leonan@fullcycle.com.br", "c_id": 2, "card": "4111111111111111"}
c.show("no pwd", "POST", "/api/checkout", base)
for pw in ["", None, "123456", "12", "1234", "wrong", " 123", "123 ", [], {}, 123, True, ["123"]]:
    c.show(f"pwd={pw!r}", "POST", "/api/checkout", dict(base, pwd=pw))
c.show("email case variant no pwd", "POST", "/api/checkout", dict(base, eml="Leonan@FullCycle.com.br"))
c.show("email array", "POST", "/api/checkout", dict(base, eml=["leonan@fullcycle.com.br"]))
c.show("seed pwd 123", "POST", "/api/checkout", dict(base, pwd="123"))
c.show("report", "GET", "/api/admin/financial-report", headers=A)

print("== new account")
c.show("new no pwd", "POST", "/api/checkout", {"usr": "N", "eml": "n@n.co", "c_id": 1, "card": "4111111111111111"})
c.show("new then 123456", "POST", "/api/checkout", {"usr": "N", "eml": "n@n.co", "c_id": 1, "card": "4111111111111111", "pwd": "123456"})
c.show("denied new", "POST", "/api/checkout", {"usr": "D", "eml": "denied@n.co", "c_id": 1, "card": "5111111111111111", "pwd": "pw"})
c.show("collide pwd (abXXX vs abYYY)", "POST", "/api/checkout", {"usr": "Col", "eml": "col@n.co", "c_id": 1, "card": "4111111111111111", "pwd": "abcdefgh"})
c.show("collide try", "POST", "/api/checkout", {"usr": "Col", "eml": "col@n.co", "c_id": 1, "card": "4111111111111111", "pwd": "abzzzzzz"})

print("== hostile")
vals = ["abc", True, False, None, "", 0, -1, 10**30, 1.5, [], {}, [1], {"a": 1}, "\ud800", "9" * 5000, " ", "a" * 300]
raws = ["NaN", "Infinity", "1e400", "-1e400", "1" + "0" * 30, "1" + "0" * 400, '"\\ud800"', '"1"', '"01"', '"1.0"', '"1e0"', '" 1"', "1.0", "2", "999", '"999999999999999"', "9007199254740993"]
n = [0]
def body(field, rawv):
    n[0] += 1
    d = {"usr": '"U"', "eml": '"h%d@h.co"' % n[0], "pwd": '"pw"', "c_id": "1", "card": '"4111111111111111"'}
    d[field] = rawv
    return "{" + ",".join(f'"{k}":{v}' for k, v in d.items()) + "}"
for f in ["usr", "eml", "pwd", "c_id", "card"]:
    for rv in [json.dumps(v) for v in vals] + raws:
        s, t, ct = c.req("POST", "/api/checkout", raw=body(f, rv))
        if s >= 500 or s == 0 or s == 200 or "json" not in ct:
            print(f"  [{s}] {f}={rv[:40]} -> {t[:100].strip()} ct={ct}")
for raw in ["", "{", "[]", "null", "5", '"x"', "{}", "[" * 100000, '{"a":' * 5000, '{"usr":"' + "a" * 200000 + '"}', '{"__proto__":{"usr":"P","eml":"p@p.co","c_id":1,"card":"4","pwd":"x"}}']:
    c.show(f"raw {raw[:20]!r}", "POST", "/api/checkout", raw=raw)
c.show("bad utf8", "POST", "/api/checkout", raw=b'{"usr":"\xff\xfe","eml":"z@z.co","pwd":"p","c_id":1,"card":"4"}')
c.show("text/plain", "POST", "/api/checkout", raw='{"usr":"T","eml":"t@t.co","pwd":"p","c_id":1,"card":"4"}', ctype="text/plain")
c.show("urlencoded", "POST", "/api/checkout", raw='usr=T&eml=t2@t.co&pwd=p&c_id=1&card=4', ctype="application/x-www-form-urlencoded")
c.show("charset bogus", "POST", "/api/checkout", raw='{}', ctype="application/json; charset=bogus")
c.show("gzip bogus", "POST", "/api/checkout", raw='{}', headers={"Content-Encoding": "gzip"})
c.show("email nul", "POST", "/api/checkout", {"usr": "Z", "eml": "nu\u0000l@z.co", "pwd": "p", "c_id": 1, "card": "4"})
c.show("usr nul", "POST", "/api/checkout", {"usr": "Z\u0000Q", "eml": "nul2@z.co", "pwd": "p", "c_id": 1, "card": "4"})
print("-- paths")
for m, p in [("GET", "/"), ("GET", "/nope"), ("GET", "/api/checkout"), ("PUT", "/api/checkout"), ("POST", "/api/users/1"), ("GET", "/api/users/1"), ("DELETE", "/api/users"), ("GET", "/api/%E0%A4%A"), ("DELETE", "/api/users/%E0%A4%A"), ("HEAD", "/nope"), ("OPTIONS", "/api/checkout"), ("GET", "/api/admin"), ("POST", "/api/admin/financial-report")]:
    c.show(f"{m} {p}", m, p)
for i in ["abc", "0", "-1", "1.5", "99999", "99999999999999999999999", "1e400", "NaN", "%00", "1%20", "01", "1;drop", "9007199254740993"]:
    c.show(f"DELETE /api/users/{i}", "DELETE", "/api/users/" + i, headers=A)

print("== delete cascade + id reuse")
s, r = c.show("victim checkout", "POST", "/api/checkout", {"usr": "Victim", "eml": "victim@v.co", "pwd": "vpw", "c_id": 2, "card": "4111111111111111"})
db = sqlite3.connect(DB)
vid = db.execute("select id from users where email='victim@v.co'").fetchone()[0]
print("  victim id", vid, "max id", db.execute("select max(id) from users").fetchone())
c.show("delete victim", "DELETE", f"/api/users/{vid}", headers=A)
c.show("delete victim again", "DELETE", f"/api/users/{vid}", headers=A)
print("  orphans enr:", db.execute("select count(*) from enrollments where user_id not in (select id from users)").fetchone(), "pay:", db.execute("select count(*) from payments where enrollment_id not in (select id from enrollments)").fetchone())
s, r = c.show("new user reuses id?", "POST", "/api/checkout", {"usr": "Heir", "eml": "heir@v.co", "pwd": "hpw", "c_id": 1, "card": "4111111111111111"})
print("  heir id", db.execute("select id from users where email='heir@v.co'").fetchone(), "audit for that id:", db.execute("select action from audit_logs where action like ?", (f"% por {vid}",)).fetchall())
c.show("report", "GET", "/api/admin/financial-report", headers=A)
print("== race same new email x8")
res = []
def w():
    res.append(c.req("POST", "/api/checkout", {"usr": "R", "eml": "race@r.co", "pwd": "p", "c_id": 1, "card": "4111"})[0])
ts = [threading.Thread(target=w) for _ in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]
print("  ", sorted(res), db.execute("select count(*) from users where email='race@r.co'").fetchone())
print("== DB")
print(db.execute("select id,name,email,length(pass),substr(pass,1,8) from users").fetchall()[:8])
print("bad users:", db.execute("select id,typeof(name),typeof(email) from users where typeof(name)!='text' or typeof(email)!='text' or length(name)>120").fetchall())
print("enr w/o payment:", db.execute("select count(*) from enrollments where id not in (select enrollment_id from payments)").fetchone())
print("fk:", db.execute("pragma foreign_key_check").fetchall())
