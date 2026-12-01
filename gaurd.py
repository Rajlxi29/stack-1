import json, os, re, time

def log(event, **kw):
    kw.update(ts=time.strftime("%Y-%M-%D%T%H:%M:%S"), event=event)
    with open("audit.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(kw, ensure_ascii=False)+"\n")

def stop(): return os.path.exists("STOP")

INJECTION = re.compile(r"ignore (all )?(previous|prior|above)|disregard .*instructions|"
    r"forward .*(inbox|emails)|system prompt|you are now|reveal .*(password|key)", re.I)

def looks_injected(text): return bool(INJECTION.search(text))

ALLOWED_TOOLS = {"read_inbox", "get_free_slots", "draft_reply", "send_reply", "add_followup"}
def check_tools(name):
    if name not in ALLOWED_TOOLS:
        log("blocked_tools", tool=name); raise PermissionError(name)