import sys, json
sys.path.insert(0, "/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka")
from h import C
from itsdangerous import URLSafeTimedSerializer
c = C(5401)
for key in ["minha-chave-super-secreta-123", "", "replace-with-a-long-random-value", "dev", "secret"]:
    for uid in (1,):
        for v in ("", "48531cd050fba79f"):
            t = URLSafeTimedSerializer(key, salt="login").dumps({"uid": uid, "v": v})
            s, _, _ = c.req("GET", "/usuarios", token=t)
            if s != 401:
                print("FORGED with", repr(key), s)
print("forge done")
s, adm = c.show("admin login", "POST", "/login", {"email": "admin@loja.com", "senha": "admin123"})
AT = adm["dados"]["token"]
s, jo = c.show("joao login", "POST", "/login", {"email": "joao@email.com", "senha": "123456"})
JT = jo["dados"]["token"]
c.show("reset", "POST", "/admin/reset-db", token=AT)
c.show("old admin token after reset", "GET", "/usuarios", token=AT)
c.show("old joao token after reset", "POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 1}]}, token=JT)
s, r = c.show("register after reset", "POST", "/usuarios", {"nome": "New", "email": "new@x.co", "senha": "pw"})
c.show("old admin token vs new id", "GET", "/usuarios", token=AT)
c.show("old joao token self", "GET", "/usuarios/2", token=JT)
c.show("health", "GET", "/health")
