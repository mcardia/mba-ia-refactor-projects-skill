import sys, json
sys.path.insert(0, "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka")
from h import C
old, new = C(5412), C(5402)
A = {"X-Admin-Token": "tok-ka-123"}
reqs = []
def add(m, p, b=None, raw=None, ctype="application/json"):
    reqs.append((m, p, b, raw, ctype))
add("GET", "/api/admin/financial-report")
B = {"usr": "Diff", "pwd": "pw", "c_id": 1, "card": "4111111111111111"}
n = 0
for extra in [{}, {"c_id": 2}, {"c_id": "1"}, {"c_id": "2"}, {"c_id": " 1"}, {"c_id": "01"}, {"c_id": "1.0"}, {"c_id": 1.0}, {"c_id": [1]}, {"c_id": True}, {"card": "4"}, {"card": "4" * 19}, {"card": "4111 1111 1111 1111"}, {"card": "4" * 65}, {"card": "4" * 200},
              {"usr": "D" * 120}, {"usr": "D" * 121}, {"usr": "D" * 500}, {"usr": " "}, {"usr": "José Ñ 日本"}, {"pwd": "p" * 128}, {"pwd": "p" * 129}, {"pwd": " "}, {"pwd": "1"}, {"eml": "nodomain"}, {"eml": "a@b"}, {"eml": "a b@c.co"}, {"eml": "a@b@c.co"},
              {"eml": "e" * 250 + "@x.co"}, {"extra": 1}, {"usr": "<b>x</b>"}, {"card": "4abc"}, {"card": " 4111"}]:
    n += 1
    b = dict(B, eml=f"diff{n}@x.co"); b.update(extra)
    add("POST", "/api/checkout", b)
add("POST", "/api/checkout", dict(B, eml="diff1@x.co"))            # existing, right pwd
add("POST", "/api/checkout", dict(B, eml="diff1@x.co", usr="Other name"))
add("POST", "/api/checkout", dict(B, eml="leonan@fullcycle.com.br", pwd="123"))
for raw, ct in [('{"usr":"R","eml":"raw1@x.co","pwd":"pw","c_id":1,"card":"4111"}', "application/json; charset=utf-8"), ('﻿{"usr":"R","eml":"raw2@x.co","pwd":"pw","c_id":1,"card":"4111"}', "application/json"),
                (' {"usr":"R","eml":"raw3@x.co","pwd":"pw","c_id":1,"card":"4111"}\n', "application/json"), ('{"usr":"R","eml":"raw4@x.co","pwd":"pw","c_id":1e0,"card":"4111"}', "application/json"),
                ('{"usr":"R","eml":"raw5@x.co","pwd":"pw","c_id":1,"card":"4111"}', "application/json; charset=iso-8859-1")]:
    add("POST", "/api/checkout", None, raw, ct)
add("GET", "/api/admin/financial-report")
for i in ["2", "02", " 2", "3.0", "4", "999"]:
    add("DELETE", "/api/users/" + i.replace(" ", "%20"))
add("GET", "/api/admin/financial-report")
for m, p, b, raw, ct in reqs:
    so, to, _ = old.req(m, p, b, raw=raw, ctype=ct)
    sn, tn, _ = new.req(m, p, b, raw=raw, ctype=ct, headers=A)
    mark = ""
    if so == 0: mark = "OLD-CRASH"
    elif 200 <= so < 300 and not 200 <= sn < 300: mark = "REGRESSION?"
    elif so < 500 and sn >= 500: mark = "NEW-5xx"
    elif so != sn: mark = "diff"
    elif m == "GET" and to != tn: mark = "BODY"
    if mark:
        d = raw if raw is not None else json.dumps(b)
        print(f"{mark:12} {m} {p} {str(d)[:90]} | old {so} {to[:70].strip()!r} | new {sn} {tn[:200 if mark == 'BODY' else 70].strip()!r}")
        if mark == "BODY": print("     old:", to[:400])
print("done", len(reqs))
