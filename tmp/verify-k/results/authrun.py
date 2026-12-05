"""Replay a spec with credentials obtained the way each README describes; compare with the original results."""
import json, sys, urllib.request, urllib.error

T = "./tmp/"


def call(base, m, p, body=None, headers=None):
    headers = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + p, data=data, method=m, headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=15)
        status, raw, ctype = r.status, r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        status, raw, ctype = e.code, e.read(), e.headers.get("Content-Type", "")
    keys = "text"
    parsed = None
    if "json" in ctype:
        parsed = json.loads(raw)
        keys = sorted(parsed) if isinstance(parsed, dict) else f"list[{len(parsed)}]"
    return status, keys, parsed, raw[:160].decode("utf-8", "replace")


def main():
    proj, base = sys.argv[1], sys.argv[2]
    spec = json.load(open(T + f"spec-{proj}.json"))
    before = json.load(open(T + f"{proj}-before.json"))
    auth = {}
    if proj == "p1":
        s, k, d, _ = call(base, "POST", "/login", {"email": "admin@loja.com", "senha": "admin123"})
        auth = {"Authorization": "Bearer " + d["dados"]["token"]}
    elif proj == "p3":
        s, k, d, _ = call(base, "POST", "/login", {"email": "joao@email.com", "password": "1234"})
        auth = {"Authorization": "Bearer " + d["token"]}
    elif proj == "p2":
        auth = {"X-Admin-Token": "test-token"}
    same = 0
    for step, old in zip(spec, before):
        body = step.get("body")
        note = ""
        if proj == "p2" and step.get("label") == "existing user":
            body = dict(body, pwd="123"); note = " [pwd added]"
        if proj == "p3" and step["p"] == "/users" and step["m"] == "POST" and body.get("password") == "abcd" and "--longpw" in sys.argv:
            body = dict(body, password="abcdefgh"); note = " [password lengthened]"
        s, k, d, snip = call(base, step["m"], step["p"], body, auth)
        ok = (s == old["status"] and k == old["keys"])
        same += ok
        flag = "SAME" if ok else "DIFF"
        print(f"{flag} {old['step']}{note}: before {old['status']} {old['keys']} | after {s} {k}" + ("" if ok else f" | {snip}"))
    print(f"identical {same}/{len(spec)}")


main()
