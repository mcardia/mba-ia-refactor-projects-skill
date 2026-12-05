import sys, json
sys.path.insert(0, "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka")
from h import C
old, new = C(5411), C(5401)
s, t, _ = new.req("POST", "/login", {"email": "admin@loja.com", "senha": "admin123"})
AT = json.loads(t)["dados"]["token"]
reqs = []
def add(m, p, b=None, raw=None, ctype="application/json"):
    reqs.append((m, p, b, raw, ctype))
for p in ["/", "/health", "/produtos", "/produtos/1", "/produtos/busca", "/produtos/busca?q=Mouse", "/produtos/busca?categoria=moveis&preco_min=10&preco_max=5000", "/produtos/busca?preco_min=1e3", "/produtos/busca?preco_min=%2010",
          "/produtos/busca?preco_min=1_000", "/produtos/busca?preco_min=0", "/produtos/busca?preco_max=0", "/produtos/busca?preco_min=-5", "/produtos/busca?categoria=", "/produtos/busca?q=%25", "/produtos/busca?q=a%27b",
          "/usuarios", "/usuarios/1", "/usuarios/2", "/pedidos", "/pedidos/usuario/2", "/pedidos/usuario/999", "/relatorios/vendas", "/produtos/"]:
    add("GET", p)
P = {"nome": "Diff Prod", "preco": 10, "estoque": 5}
for extra in [{}, {"descricao": "d"}, {"descricao": None}, {"descricao": ""}, {"descricao": "d" * 3000}, {"categoria": "livros"}, {"categoria": None}, {"categoria": ""}, {"preco": 0}, {"preco": 0.01}, {"preco": 1e9}, {"preco": 2e9}, {"preco": 1e12},
              {"estoque": 0}, {"estoque": 5.0}, {"estoque": 5.5}, {"estoque": 2 * 10**9}, {"estoque": 10**12}, {"nome": "ab"}, {"nome": "  "}, {"nome": " a "}, {"nome": "n" * 200}, {"nome": "O'Brien \"x\""}, {"ativo": 0}, {"id": 99}, {"preco": True}, {"estoque": True}]:
    add("POST", "/produtos", dict(P, **extra))
    add("PUT", "/produtos/2", dict(P, **extra))
n = 0
for b in [{"nome": "N", "email": "d1@x.co", "senha": "s"}, {"nome": "N", "email": "nodomain", "senha": "s"}, {"nome": "N", "email": "a@b", "senha": "s"}, {"nome": " ", "email": "d2@x.co", "senha": "s"}, {"nome": "N", "email": "d3@x.co", "senha": " "},
          {"nome": "N" * 250, "email": "d4@x.co", "senha": "s"}, {"nome": "N", "email": "d5@x.co", "senha": "s" * 250}, {"nome": "N", "email": "joao@email.com", "senha": "s"}, {"nome": "N", "email": "d6@x.co", "senha": "s", "tipo": "admin"}, {"nome": "N", "email": "a b@c.co", "senha": "s"}]:
    add("POST", "/usuarios", b)
for b in [{"email": "joao@email.com", "senha": "123456"}, {"email": "maria@email.com", "senha": "senha123"}, {"email": "JOAO@email.com", "senha": "123456"}, {"email": "joao@email.com", "senha": "123456", "x": 1}, {"email": "nodomain", "senha": "s"}]:
    add("POST", "/login", b)
I = lambda pid, q: {"produto_id": pid, "quantidade": q}
for b in [{"usuario_id": 1, "itens": [I(1, 1)]}, {"usuario_id": 2, "itens": [I(2, 1), I(3, 2)]}, {"usuario_id": "2", "itens": [I(2, 1)]}, {"usuario_id": 2, "itens": [I("2", 1)]}, {"usuario_id": 2, "itens": [I(2, "1")]}, {"usuario_id": 2, "itens": [I(2, 1.0)]},
          {"usuario_id": 2, "itens": [I(2, 1.5)]}, {"usuario_id": 2, "itens": [I(2, 0)]}, {"usuario_id": 2, "itens": [I(2, 1), I(2, 1)]}, {"usuario_id": 2, "itens": [dict(I(2, 1), preco=1)]}, {"usuario_id": 999, "itens": [I(2, 1)]}, {"usuario_id": 2.0, "itens": [I(2, 1)]},
          {"usuario_id": 2, "itens": [I(10, 100)]}, {"usuario_id": 2, "itens": [I(4, 1)] * 101}, {"usuario_id": 2, "itens": {"produto_id": 2, "quantidade": 1}}]:
    add("POST", "/pedidos", b)
for b in [{"status": "aprovado"}, {"status": "enviado"}, {"status": "entregue"}, {"status": "pendente"}, {"status": "cancelado"}, {"status": "cancelado"}, {"status": "pendente"}, {"status": "aprovado"}, {"status": "Aprovado"}, {"status": "aprovado", "x": 1}]:
    add("PUT", "/pedidos/1/status", b)
add("PUT", "/pedidos/999/status", {"status": "aprovado"})
for raw, ct in [('{"email":"joao@email.com","senha":"123456"}', "application/json; charset=utf-8"), ('{"email":"joao@email.com","senha":"123456"}', "application/vnd.api+json"), ('﻿{"email":"joao@email.com","senha":"123456"}', "application/json"),
                (' {"email":"joao@email.com","senha":"123456"}\n', "application/json"), ('{"email":"joao@email.com","senha":"123456"}', "text/plain"), ('{"email":"joao@email.com","senha":"123456"}', None)]:
    add("POST", "/login", None, raw, ct)
for sql in ["SELECT 1 AS a", "select count(*) c from produtos", "  SELECT nome FROM produtos LIMIT 1;", "SELECT * FROM usuarios", "WITH x AS (SELECT 1 a) SELECT a FROM x", "SELECT date('now') d", "SELECT nome FROM produtos ORDER BY random() LIMIT 1", "SELECT upper(nome) n, length(nome) l, round(preco) r, abs(-1) a, coalesce(null,1) c FROM produtos LIMIT 1",
            "SELECT p.id, u.nome FROM pedidos p JOIN usuarios u ON u.id = p.usuario_id", "SELECT group_concat(nome) g, sum(preco) s, avg(preco) a, max(preco) m FROM produtos", "SELECT typeof(1) t, printf('%d', 3) p, json_object('a',1) j", "SELECT * FROM sqlite_master", "EXPLAIN SELECT 1", "SELECT 1 UNION SELECT 2",
            "SELECT strftime('%Y', criado_em) y, count(*) c FROM pedidos GROUP BY 1", "SELECT nome FROM produtos WHERE nome LIKE 'M%' AND id IN (SELECT produto_id FROM itens_pedido)"]:
    add("POST", "/admin/query", {"sql": sql})
add("DELETE", "/produtos/7"); add("DELETE", "/produtos/2"); add("GET", "/pedidos"); add("GET", "/relatorios/vendas"); add("POST", "/admin/reset-db"); add("GET", "/health"); add("GET", "/produtos")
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
            do, dn = jo.get("dados", jo), jn.get("dados", jn)
            ko = set(do[0].keys()) if isinstance(do, list) and do else set(do.keys()) if isinstance(do, dict) else set()
            kn = set(dn[0].keys()) if isinstance(dn, list) and dn else set(dn.keys()) if isinstance(dn, dict) else set()
            if ko != kn: mark = f"KEYS -{sorted(ko - kn)} +{sorted(kn - ko)}"
            elif isinstance(do, list) and len(do) != len(dn): mark = f"LEN {len(do)} vs {len(dn)}"
            elif "relatorios" in p and do != dn: mark = f"VAL {do} vs {dn}"
        except Exception as e: mark = "cmp-exc " + repr(e)
    if mark:
        d = raw if raw is not None else json.dumps(b)
        print(f"{mark:12} {m} {p} {str(d)[:80]} | old {so} {to[:60].strip()!r} | new {sn} {tn[:70].strip()!r}")
print("done", len(reqs))
