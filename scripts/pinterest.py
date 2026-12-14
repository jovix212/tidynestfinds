#!/usr/bin/env python3
"""Pinterest poster for Tidy Nest Finds (runs in GitHub Actions only).

Secrets (GitHub repo secrets, never in chat or code): PINTEREST_APP_ID, PINTEREST_APP_SECRET.
The rotating refresh token is stored encrypted in data/pinterest_token.enc,
with a key derived from the app secret, so no other secret is needed.

  python3 scripts/pinterest.py connect <code>   # first-time / re-authorise
  python3 scripts/pinterest.py post             # publish queued pins that are due
"""
import base64, datetime as dt, hashlib, json, os, subprocess, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(ROOT, "data", "pinterest_token.enc")
QUEUE_FILE = os.path.join(ROOT, "data", "queue.json")
CFG = json.load(open(os.path.join(ROOT, "config.json")))
API = "https://api-sandbox.pinterest.com/v5" if CFG.get("pinterest_sandbox", True) else "https://api.pinterest.com/v5"
PROD = "https://api.pinterest.com/v5"  # OAuth + account reads always use production
REDIRECT = "https://jovix212.github.io/tidynestfinds/oauth/"
APP_ID, SECRET = os.environ["PINTEREST_APP_ID"], os.environ["PINTEREST_APP_SECRET"]
KEY = hashlib.sha256(("tidynest-token-v1:" + SECRET).encode()).hexdigest()
MAX_PER_RUN = 2  # keeps posting gentle even if the queue backs up

def mask(v):
    if v and os.environ.get("GITHUB_ACTIONS"): print(f"::add-mask::{v}")

def http(method, url, data=None, token=None, form=False):
    headers = {}
    if form:
        body = urllib.parse.urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        headers["Authorization"] = "Basic " + base64.b64encode(f"{APP_ID}:{SECRET}".encode()).decode()
    else:
        body = json.dumps(data).encode() if data is not None else None
        headers["Content-Type"] = "application/json"
    if token: headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Pinterest API {e.code} on {method} {url.split('?')[0]}: {e.read()[:300]!r}")

def enc(text):
    return subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-a", "-A", "-pass", "env:TNKEY"],
                          input=text.encode(), capture_output=True, check=True, env={**os.environ, "TNKEY": KEY}).stdout.decode()

def dec(blob):
    return subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-a", "-A", "-pass", "env:TNKEY"],
                          input=blob.encode(), capture_output=True, check=True, env={**os.environ, "TNKEY": KEY}).stdout.decode()

def save_tokens(t):
    for k in ("access_token", "refresh_token"): mask(t.get(k))
    rec = {"refresh_token": t["refresh_token"], "saved_at": dt.datetime.utcnow().isoformat() + "Z",
           "refresh_expires_in": t.get("refresh_token_expires_in"), "refresh_expires_at": t.get("refresh_token_expires_at")}
    open(TOKEN_FILE, "w").write(enc(json.dumps(rec)) + "\n")
    print("Token saved. Refresh token expiry:", rec["refresh_expires_at"] or f"{rec['refresh_expires_in']}s")

def connect(code):
    mask(code)
    t = http("POST", PROD + "/oauth/token", {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT}, form=True)
    save_tokens(t)
    me = http("GET", PROD + "/user_account", token=t["access_token"])
    print("Connected to Pinterest account:", me.get("username"))

def access_token():
    if not os.path.exists(TOKEN_FILE): raise SystemExit("Not connected yet: run the Connect Pinterest workflow.")
    rec = json.loads(dec(open(TOKEN_FILE).read().strip()))
    mask(rec["refresh_token"])
    t = http("POST", PROD + "/oauth/token", {"grant_type": "refresh_token", "refresh_token": rec["refresh_token"]}, form=True)
    if t.get("refresh_token"): save_tokens(t)  # Pinterest rotates refresh tokens: always keep the newest
    mask(t["access_token"]); return t["access_token"]

def boards(tok):
    out, bm = {}, None
    while True:
        r = http("GET", API + "/boards?page_size=100" + (f"&bookmark={bm}" if bm else ""), token=tok)
        for b in r.get("items", []): out[b["name"]] = b["id"]
        bm = r.get("bookmark")
        if not bm: return out

def post():
    queue = json.load(open(QUEUE_FILE)) if os.path.exists(QUEUE_FILE) else []
    now = dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S")
    due = [p for p in queue if p.get("status") == "queued" and p["publish_at_utc"] <= now][:MAX_PER_RUN]
    tok = access_token()  # refresh every run so the rotating token never lapses
    if not due: print("Nothing due."); return
    bmap = boards(tok)
    for p in due:
        if p["board"] not in bmap:
            bmap[p["board"]] = http("POST", API + "/boards", {"name": p["board"], "privacy": "PUBLIC"}, token=tok)["id"]
        r = http("POST", API + "/pins", {"board_id": bmap[p["board"]], "title": p["title"][:100], "description": p["description"][:500],
                                          "link": p["link"], "alt_text": p["title"][:500],
                                          "media_source": {"source_type": "image_url", "url": p["image_url"]}}, token=tok)
        p["status"], p["pin_id"], p["posted_at_utc"] = "posted", r.get("id"), now
        print("Posted:", p["title"], r.get("id"))
    json.dump(queue, open(QUEUE_FILE, "w"), indent=1)

if __name__ == "__main__":
    {"connect": lambda: connect(sys.argv[2].strip()), "post": post}[sys.argv[1]]()
