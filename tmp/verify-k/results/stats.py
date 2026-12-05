import json, sys
base = "./tmp/"
tot = [0, 0, 0]
for p in ("p1k", "p2k", "p3k"):
    for ph in ("phase12", "phase3"):
        path = base + f"{p}-{ph}.jsonl"
        init = None
        result = None
        tools = {}
        mod = []
        last_text = ""
        n = 0
        for raw in open(path, encoding="utf-8"):
            raw = raw.strip()
            if not raw:
                continue
            e = json.loads(raw)
            n += 1
            if e.get("type") == "system" and e.get("subtype") == "init" and init is None:
                init = e
            if e.get("type") == "result":
                result = e
            if e.get("type") == "assistant":
                for b in e["message"]["content"]:
                    if b.get("type") == "tool_use":
                        tools[b["name"]] = tools.get(b["name"], 0) + 1
                        if b["name"] in ("Write", "Edit", "NotebookEdit", "MultiEdit"):
                            mod.append((b["name"], b["input"].get("file_path")))
                        if b["name"] == "Bash":
                            mod.append(("Bash", b["input"].get("command")[:200]))
                    if b.get("type") == "text" and b["text"].strip():
                        last_text = b["text"]
        print("=====", p, ph, "events", n)
        print(" init: version", init.get("claude_code_version"), "model", init.get("model"), "cwd", init.get("cwd"), "perm", init.get("permissionMode"), "session", init.get("session_id"))
        print(" result: subtype", result.get("subtype"), "turns", result.get("num_turns"), "dur_s", result.get("duration_ms") / 1000, "api_s", result.get("duration_api_ms", 0) / 1000, "cost", result.get("total_cost_usd"), "is_error", result.get("is_error"), "session", result.get("session_id"))
        print(" modelUsage:", list((result.get("modelUsage") or {}).keys()))
        print(" denials:", len(result.get("permission_denials") or []))
        print(" tools:", tools)
        tot[0] += result.get("num_turns"); tot[1] += result.get("duration_ms") / 1000; tot[2] += result.get("total_cost_usd")
        if ph == "phase12":
            for m in mod:
                print("   CALL", m)
            print(" LAST TEXT TAIL:", last_text[-500:])
print("TOTAL turns", tot[0], "dur_s", tot[1], "cost", tot[2])
