import sys, json, threading, sqlite3
sys.path.insert(0, "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka")
from h import C
c = C(5401)
DB = "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka/p1.db"

print("== anon access")
for m, p, b in [("GET", "/usuarios", None), ("GET", "/usuarios/1", None), ("GET", "/pedidos", None),
                ("GET", "/pedidos/usuario/1", None), ("PUT", "/pedidos/1/status", {"status": "aprovado"}),
                ("GET", "/relatorios/vendas", None), ("POST", "/admin/reset-db", None),
                ("POST", "/admin/query", {"sql": "select 1"}), ("POST", "/produtos", {"nome": "xx", "preco": 1, "estoque": 1}),
                ("PUT", "/produtos/1", {"nome": "xx", "preco": 1, "estoque": 1}), ("DELETE", "/produtos/1", None),
                ("POST", "/pedidos", {"usuario_id": 1, "itens": [{"produto_id": 1, "quantidade": 1}]}),
                ("GET", "/health", None), ("GET", "/", None)]:
    c.show(f"anon {m} {p}", m, p, b)
for tok in ["", "null", "undefined", "None", "admin", "e30.x.y"]:
    c.show(f"token={tok!r} GET /usuarios", "GET", "/usuarios", headers={"Authorization": "Bearer " + tok})
c.show("basic auth", "GET", "/usuarios", headers={"Authorization": "Basic YWRtaW46YWRtaW4="})

print("== sqli login")
c.show("sqli", "POST", "/login", {"email": "admin@loja.com", "senha": "' OR '1'='1"})
c.show("sqli2", "POST", "/login", {"email": "' OR 1=1 --", "senha": "x"})
c.show("busca union", "GET", "/produtos/busca?q=%27%20UNION%20SELECT%201,2,3,4,5,6,7,8--")
c.show("busca cat", "GET", "/produtos/busca?categoria=%27%20OR%201=1--")
s, adm = c.show("admin login", "POST", "/login", {"email": "admin@loja.com", "senha": "admin123"})
AT = adm["dados"]["token"]
s, jo = c.show("joao login", "POST", "/login", {"email": "joao@email.com", "senha": "123456"})
JT = jo["dados"]["token"]; JID = jo["dados"]["id"]
print("== cliente privilege")
for m, p, b in [("GET", "/usuarios", None), ("GET", "/usuarios/1", None), ("GET", f"/usuarios/{JID}", None), ("GET", "/pedidos", None),
                ("GET", "/pedidos/usuario/1", None), ("PUT", "/pedidos/1/status", {"status": "aprovado"}),
                ("GET", "/relatorios/vendas", None), ("POST", "/admin/reset-db", None),
                ("POST", "/admin/query", {"sql": "select 1"}), ("POST", "/produtos", {"nome": "xx", "preco": 1, "estoque": 1}),
                ("PUT", "/produtos/1", {"nome": "xx", "preco": 1, "estoque": 1}), ("DELETE", "/produtos/1", None),
                ("POST", "/pedidos", {"usuario_id": 1, "itens": [{"produto_id": 1, "quantidade": 1}]}),
                ("POST", "/pedidos", {"usuario_id": 3, "itens": [{"produto_id": 1, "quantidade": 1}]})]:
    c.show(f"joao {m} {p}", m, p, b, token=JT)
print("== self-register escalate")
s, r = c.show("register tipo admin", "POST", "/usuarios", {"nome": "Evil", "email": "evil@x.com", "senha": "p", "tipo": "admin", "id": 1})
s, ev = c.show("evil login", "POST", "/login", {"email": "evil@x.com", "senha": "p"})
ET = ev["dados"]["token"]
c.show("evil GET /usuarios", "GET", "/usuarios", token=ET)
c.show("register dup admin email", "POST", "/usuarios", {"nome": "Evil2", "email": "admin@loja.com", "senha": "p2"})
s, e2 = c.show("login dup admin email", "POST", "/login", {"email": "admin@loja.com", "senha": "p2"})
if s == 200:
    c.show("dup GET /usuarios", "GET", "/usuarios", token=e2["dados"]["token"])
c.show("admin still logs in", "POST", "/login", {"email": "admin@loja.com", "senha": "admin123"})
print("== admin")
s, us = c.show("admin GET /usuarios", "GET", "/usuarios", token=AT)
print("   senha in payload:", "senha" in json.dumps(us), "scrypt" in json.dumps(us))
c.show("admin query *", "POST", "/admin/query", {"sql": "SELECT * FROM usuarios"}, token=AT)
c.show("admin query oracle", "POST", "/admin/query", {"sql": "SELECT id FROM usuarios WHERE senha LIKE 'scrypt%'"}, token=AT)
c.show("admin query sub", "POST", "/admin/query", {"sql": "SELECT (SELECT group_concat(senha) FROM usuarios u) x, substr(u2.senha,1,5) FROM usuarios u2"}, token=AT)
c.show("admin query write", "POST", "/admin/query", {"sql": "UPDATE usuarios SET tipo='admin'"}, token=AT)
c.show("admin query multi", "POST", "/admin/query", {"sql": "SELECT 1; DROP TABLE usuarios"}, token=AT)
c.show("admin query pragma", "POST", "/admin/query", {"sql": "PRAGMA table_info(usuarios)"}, token=AT)
c.show("admin query attach", "POST", "/admin/query", {"sql": "ATTACH DATABASE '/tmp/x.db' AS x"}, token=AT)
c.show("admin query sql=5", "POST", "/admin/query", {"sql": 5}, token=AT)
c.show("admin query blob", "POST", "/admin/query", {"sql": "SELECT x'00ff' AS b"}, token=AT)
c.show("admin query cte", "POST", "/admin/query", {"sql": "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c WHERE x<5) SELECT x FROM c"}, token=AT)
c.show("admin query master", "POST", "/admin/query", {"sql": "SELECT name FROM sqlite_master"}, token=AT)

print("== hostile inputs")
bad_vals = ["abc", True, False, None, "", 0, -1, 10**30, 1.5, [], {}, [1], {"a": 1}, "\ud800", "9" * 5000]
raws = ["NaN", "Infinity", "-Infinity", "1e400", "-1e400", "1" + "0" * 30, "1" + "0" * 5000, '"\\ud800"']
def prod(field, rawv):
    base = {"nome": '"Prod X"', "preco": "10", "estoque": "5", "descricao": '"d"', "categoria": '"geral"'}
    base[field] = rawv
    return "{" + ",".join(f'"{k}":{v}' for k, v in base.items()) + "}"
for f in ["nome", "preco", "estoque", "descricao", "categoria"]:
    for v in bad_vals:
        rv = json.dumps(v)
        for m, p in [("POST", "/produtos"), ("PUT", "/produtos/2")]:
            s, t, ct = c.req(m, p, raw=prod(f, rv), token=AT)
            if s >= 500 or s in (200, 201) or "json" not in ct:
                print(f"  [{s}] {m} {p} {f}={rv[:40]} -> {t[:120].strip()}")
    for rv in raws:
        for m, p in [("POST", "/produtos"), ("PUT", "/produtos/2")]:
            s, t, ct = c.req(m, p, raw=prod(f, rv), token=AT)
            if s >= 500 or s in (200, 201) or "json" not in ct:
                print(f"  [{s}] {m} {p} {f}={rv[:40]} -> {t[:120].strip()}")
c.show("long nome", "POST", "/produtos", {"nome": "a" * 100000, "preco": 1, "estoque": 1}, token=AT)
c.show("long desc", "POST", "/produtos", {"nome": "ab", "preco": 1, "estoque": 1, "descricao": "a" * 100000}, token=AT)
c.show("2MB body", "POST", "/produtos", raw='{"nome":"' + "a" * 2_000_000 + '"}', token=AT)
for raw in ["", "{", "[]", "null", "5", '"x"', "{}", "\xff\xfe", "[" * 100000, '{"a":' * 5000]:
    for m, p in [("POST", "/produtos"), ("PUT", "/produtos/2"), ("POST", "/login"), ("POST", "/usuarios"), ("POST", "/pedidos"), ("PUT", "/pedidos/1/status"), ("POST", "/admin/query")]:
        s, t, ct = c.req(m, p, raw=raw.encode("latin-1") if raw == "\xff\xfe" else raw, token=AT)
        if s >= 500 or s in (200, 201) or "json" not in ct:
            print(f"  [{s}] {m} {p} raw={raw[:20]!r} -> {t[:120].strip()}")
c.show("no ctype", "POST", "/login", raw='{"email":"admin@loja.com","senha":"admin123"}', ctype=None)
print("-- users/login")
for f in ["nome", "email", "senha"]:
    for v in bad_vals + ["a@b", "a b@c.d", "a" * 300 + "@b.co"]:
        b = {"nome": "N", "email": "n@n.co", "senha": "s"}; b[f] = v
        for p in ["/usuarios", "/login"]:
            s, t, ct = c.req("POST", p, raw=json.dumps(b))
            if s >= 500 or s in (200, 201) or "json" not in ct:
                print(f"  [{s}] POST {p} {f}={json.dumps(v)[:40]} -> {t[:120].strip()}")
print("-- pedidos")
for f in ["usuario_id", "itens", "produto_id", "quantidade"]:
    for rv in [json.dumps(v) for v in bad_vals] + raws + ["99999", "1.0", "2.5", '"1"']:
        d = {"usuario_id": "1", "produto_id": "1", "quantidade": "1"}
        if f == "itens":
            raw = '{"usuario_id":1,"itens":%s}' % rv
        else:
            d[f] = rv
            raw = '{"usuario_id":%s,"itens":[{"produto_id":%s,"quantidade":%s}]}' % (d["usuario_id"], d["produto_id"], d["quantidade"])
        s, t, ct = c.req("POST", "/pedidos", raw=raw, token=AT)
        if s >= 500 or s in (200, 201) or "json" not in ct:
            print(f"  [{s}] POST /pedidos {f}={rv[:40]} -> {t[:120].strip()}")
c.show("itens list of non-dict", "POST", "/pedidos", {"usuario_id": 1, "itens": [1, "a", None]}, token=AT)
c.show("itens 101", "POST", "/pedidos", {"usuario_id": 1, "itens": [{"produto_id": 1, "quantidade": 1}] * 101}, token=AT)
c.show("qty over stock", "POST", "/pedidos", {"usuario_id": 1, "itens": [{"produto_id": 1, "quantidade": 999}]}, token=AT)
c.show("dup items over stock", "POST", "/pedidos", {"usuario_id": 1, "itens": [{"produto_id": 6, "quantidade": 5}, {"produto_id": 6, "quantidade": 5}]}, token=AT)
c.show("produto 6 after failed", "GET", "/produtos/6")
print("-- status")
for rv in [json.dumps(v) for v in bad_vals] + raws:
    s, t, ct = c.req("PUT", "/pedidos/1/status", raw='{"status":%s}' % rv, token=AT)
    if s >= 500 or s in (200, 201) or "json" not in ct:
        print(f"  [{s}] status={rv[:40]} -> {t[:120].strip()}")
c.show("status missing order", "PUT", "/pedidos/99999/status", {"status": "aprovado"}, token=AT)
print("-- paths/query")
for p in ["/produtos/abc", "/produtos/-1", "/produtos/0", "/produtos/99999999999999999999999", "/produtos/9223372036854775807", "/produtos/9223372036854775808",
          "/produtos/1.5", "/produtos/NaN", "/produtos/1e400", "/nope", "/produtos/1/x", "/usuarios/99999999999999999999999", "/pedidos/usuario/99999999999999999999",
          "/produtos/busca?preco_min=abc", "/produtos/busca?preco_min=NaN", "/produtos/busca?preco_max=Infinity", "/produtos/busca?preco_min=1e400",
          "/produtos/busca?preco_min=", "/produtos/busca?preco_min=-1&preco_max=1e30", "/produtos/busca?q=%ED%A0%80", "/produtos/busca?q=%FF", "/produtos/busca?q=" + "a" * 5000,
          "/produtos/busca?categoria=%00", "/produtos/busca?q=%00", "/produtos/%00", "/%ED%A0%80", "/admin", "/admin/query"]:
    c.show("GET " + p[:60], "GET", p, token=AT)
for m, p in [("DELETE", "/produtos"), ("PATCH", "/produtos/1"), ("POST", "/health"), ("PUT", "/login"), ("DELETE", "/usuarios/1"), ("OPTIONS", "/produtos"), ("HEAD", "/nope"), ("TRACE", "/")]:
    c.show(f"{m} {p}", m, p, token=AT)
c.show("delete missing", "DELETE", "/produtos/99999", token=AT)
c.show("put missing", "PUT", "/produtos/99999", {"nome": "xx", "preco": 1, "estoque": 1}, token=AT)
c.show("put bad cat", "PUT", "/produtos/2", {"nome": "xx", "preco": 1, "estoque": 1, "categoria": "zzz"}, token=AT)
c.show("put short name", "PUT", "/produtos/2", {"nome": "x", "preco": 1, "estoque": 1}, token=AT)

print("== order flow / stock")
s, r = c.show("joao order", "POST", "/pedidos", {"usuario_id": JID, "itens": [{"produto_id": 3, "quantidade": 4}]}, token=JT)
pid = r["dados"]["pedido_id"]
print("  stock p3", c.req("GET", "/produtos/3")[1][:140])
c.show("delete referenced product", "DELETE", "/produtos/3", token=AT)
c.show("cancel", "PUT", f"/pedidos/{pid}/status", {"status": "cancelado"}, token=AT)
c.show("cancel again", "PUT", f"/pedidos/{pid}/status", {"status": "cancelado"}, token=AT)
print("  stock p3", c.req("GET", "/produtos/3")[1][:140])
c.show("uncancel", "PUT", f"/pedidos/{pid}/status", {"status": "pendente"}, token=AT)
c.show("neg qty", "POST", "/pedidos", {"usuario_id": JID, "itens": [{"produto_id": 3, "quantidade": -5}]}, token=JT)
c.show("order for missing user (admin)", "POST", "/pedidos", {"usuario_id": 9999, "itens": [{"produto_id": 3, "quantidade": 1}]}, token=AT)
c.show("joao own orders", "GET", f"/pedidos/usuario/{JID}", token=JT)
print("== concurrency: product 8 stock 40; 30 threads x 2")
res = []
def w():
    res.append(c.req("POST", "/pedidos", {"usuario_id": JID, "itens": [{"produto_id": 8, "quantidade": 2}]}, token=JT)[0])
ts = [threading.Thread(target=w) for _ in range(30)]
[t.start() for t in ts]; [t.join() for t in ts]
print("  statuses", {k: res.count(k) for k in set(res)}, c.req("GET", "/produtos/8")[1][:160])
c.show("report", "GET", "/relatorios/vendas", token=AT)

print("== DB check")
db = sqlite3.connect(DB)
print(db.execute("select id,email,substr(senha,1,12),tipo from usuarios").fetchall())
print("bad products:", db.execute("select id,nome,preco,estoque,typeof(preco),typeof(estoque) from produtos where typeof(preco) not in ('real','integer') or typeof(estoque)!='integer' or estoque<0 or preco<0 or length(nome)>200").fetchall())
print("bad orders:", db.execute("select * from pedidos where total<0 or total is null").fetchall())
print("orphan orders:", db.execute("select count(*) from pedidos where id not in (select pedido_id from itens_pedido)").fetchall())
print("count produtos", db.execute("select count(*) from produtos").fetchall())
