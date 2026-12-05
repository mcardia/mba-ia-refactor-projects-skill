import http.client, json


class C:
    def __init__(self, port):
        self.port = port

    def req(self, method, path, body=None, token=None, raw=None, headers=None, ctype="application/json"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        h = dict(headers or {})
        data = None
        if raw is not None:
            data = raw if isinstance(raw, bytes) else raw.encode("utf-8", "surrogatepass")
            if ctype:
                h["Content-Type"] = ctype
        elif body is not None:
            data = json.dumps(body).encode()
            h["Content-Type"] = ctype
        if token:
            h["Authorization"] = "Bearer " + token
        try:
            conn.request(method, path, body=data, headers=h)
            r = conn.getresponse()
            txt = r.read().decode("utf-8", "replace")
            ct = r.getheader("Content-Type", "")
            status = r.status
        except Exception as e:
            return 0, "EXC " + repr(e), ""
        finally:
            conn.close()
        return status, txt, ct

    def show(self, label, *a, **k):
        s, t, ct = self.req(*a, **k)
        flag = ""
        if s >= 500 or s == 0:
            flag = "  <<<<< 5xx"
        if "json" not in ct and s != 204:
            flag += "  <<<<< NON-JSON " + ct
        print(f"[{s}] {label}: {t[:300].strip()}{flag}")
        try:
            return s, json.loads(t)
        except Exception:
            return s, t
