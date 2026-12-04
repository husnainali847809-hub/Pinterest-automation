import html
import json
import os
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlencode, urlparse, parse_qs

import requests

HOST = "127.0.0.1"
PORT = int(os.getenv("PINTEREST_DEMO_PORT", "8765"))
REDIRECT_URI = f"http://localhost:{PORT}/callback"
CLIENT_ID = os.getenv("PINTEREST_CLIENT_ID", "").strip()
CLIENT_SECRET = os.getenv("PINTEREST_CLIENT_SECRET", "").strip()
TOKEN_FILE = ".pinterest_token.json"
SCOPES = "boards:read,boards:write,pins:read,pins:write"
STATE = secrets.token_urlsafe(24)
SESSION = {"token": None, "boards": [], "message": "Connect your Pinterest account to begin."}

def page(body):
    return """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>SmartTools Hub Publisher — Pinterest Demo</title><style>
    body{font:16px/1.6 system-ui;margin:0;background:#f4f5f8;color:#20232a}
    main{max-width:760px;margin:40px auto;padding:24px;background:white;border-radius:16px}
    h1{font-size:28px} .btn{display:inline-block;padding:12px 18px;background:#bd081c;color:white;text-decoration:none;border-radius:8px;border:0;font-weight:700;cursor:pointer}
    .muted{color:#606875} .panel{padding:16px;background:#f6f7fa;border-radius:10px;margin:16px 0}
    label{display:block;font-weight:600;margin:12px 0 6px}input,select{width:100%;padding:11px;border:1px solid #ccd1da;border-radius:7px;box-sizing:border-box}
    button{font:inherit} .ok{color:#147d43;font-weight:600}
    </style></head><body><main>""" + body + "</main></body></html>"

def api_headers():
    return {"Authorization": "Bearer " + SESSION["token"]["access_token"],
            "Content-Type": "application/json"}

def load_boards():
    r = requests.get("https://api.pinterest.com/v5/boards",
                     headers=api_headers(), params={"page_size": 100}, timeout=30)
    r.raise_for_status()
    SESSION["boards"] = r.json().get("items", [])

def home():
    status = html.escape(SESSION["message"])
    connected = SESSION["token"] is not None
    if not connected:
        return page(f"""<h1>SmartTools Hub Publisher</h1>
        <p class="muted">Personal Pinterest publishing demo</p><div class="panel">{status}</div>
        <a class="btn" href="/connect">Connect Pinterest account</a>
        <p class="muted">Requested permissions: {html.escape(SCOPES)}</p>""")
    options = "".join(f'<option value="{html.escape(b["id"], quote=True)}">{html.escape(b.get("name","Untitled board"))}</option>'
                      for b in SESSION["boards"])
    if not options:
        options = '<option value="">No boards returned — check boards:read permission</option>'
    return page(f"""<h1>SmartTools Hub Publisher</h1><p class="ok">Pinterest account connected successfully.</p>
    <div class="panel">{status}</div><p>Boards found: <b>{len(SESSION["boards"])}</b></p>
    <form method="post" action="/publish">
      <label>Choose Pinterest board</label><select name="board_id" required>{options}</select>
      <label>Pin title</label><input name="title" maxlength="100" required value="SmartTools Hub — Free Online Tools">
      <label>Pin description</label><input name="description" maxlength="800" required value="Explore practical free online tools and helpful guides at SmartTools Hub.">
      <label>Article URL</label><input name="link" type="url" required value="https://husnainali847809-hub.github.io/Smart-Tools-Hub/">
      <label>Public image URL (2:3 cover image)</label><input name="image_url" type="url" required placeholder="https://.../cover.jpg">
      <p><button class="btn" type="submit">Publish test Pin</button></p>
    </form><p><a href="/boards">Refresh boards</a> · <a href="/disconnect">Disconnect</a></p>""")

class Handler(BaseHTTPRequestHandler):
    def send_html(self, body, code=200):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            return self.send_html(home())
        if path == "/connect":
            if not CLIENT_ID or not CLIENT_SECRET:
                SESSION["message"] = "Set PINTEREST_CLIENT_ID and PINTEREST_CLIENT_SECRET before connecting."
                return self.send_html(home(), 400)
            params = {"client_id": CLIENT_ID, "redirect_uri": REDIRECT_URI,
                      "response_type": "code", "scope": SCOPES, "state": STATE}
            self.send_response(302)
            self.send_header("Location", "https://www.pinterest.com/oauth/?" + urlencode(params))
            self.end_headers()
            return
        if path == "/callback":
            q = parse_qs(urlparse(self.path).query)
            if q.get("state", [""])[0] != STATE:
                return self.send_html(page("<h1>Authorization failed</h1><p>OAuth state did not match. Restart the demo.</p>"), 400)
            if q.get("error"):
                SESSION["message"] = "Pinterest authorization was declined: " + q["error"][0]
                return self.send_html(home(), 400)
            code = q.get("code", [""])[0]
            if not code:
                return self.send_html(page("<h1>Authorization failed</h1><p>No authorization code was returned.</p>"), 400)
            try:
                r = requests.post("https://api.pinterest.com/v5/oauth/token",
                    auth=(CLIENT_ID, CLIENT_SECRET),
                    data={"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT_URI},
                    headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30)
                r.raise_for_status()
                SESSION["token"] = r.json()
                with open(TOKEN_FILE, "w", encoding="utf-8") as f:
                    json.dump(SESSION["token"], f, indent=2)
                load_boards()
                SESSION["message"] = "OAuth completed. Token saved locally; never commit or share it."
                return self.send_html(home())
            except Exception as e:
                SESSION["token"] = None
                SESSION["message"] = "Token exchange or board lookup failed: " + str(e)[:500]
                return self.send_html(home(), 500)
        if path == "/boards":
            try:
                load_boards()
                SESSION["message"] = "Board list refreshed."
            except Exception as e:
                SESSION["message"] = "Could not load boards: " + str(e)[:400]
            self.send_response(303); self.send_header("Location", "/"); self.end_headers(); return
        if path == "/disconnect":
            SESSION["token"] = None; SESSION["boards"] = []
            SESSION["message"] = "Disconnected in this demo. Revoke tokens in Pinterest if you need to invalidate them."
            try:
                if os.path.exists(TOKEN_FILE): os.remove(TOKEN_FILE)
            except OSError: pass
            self.send_response(303); self.send_header("Location", "/"); self.end_headers(); return
        self.send_html(page("<h1>Not found</h1>"), 404)

    def do_POST(self):
        if urlparse(self.path).path != "/publish" or not SESSION["token"]:
            return self.send_html(page("<h1>Connect Pinterest first</h1>"), 401)
        length = int(self.headers.get("Content-Length", "0"))
        from urllib.parse import parse_qs
        form = parse_qs(self.rfile.read(length).decode())
        get = lambda k: form.get(k, [""])[0].strip()
        payload = {"board_id": get("board_id"), "title": get("title")[:100],
                   "description": get("description")[:800], "link": get("link"),
                   "alt_text": get("title")[:500],
                   "media_source": {"source_type": "image_url", "url": get("image_url")}}
        try:
            r = requests.post("https://api.pinterest.com/v5/pins", json=payload,
                              headers=api_headers(), timeout=60)
            r.raise_for_status()
            pin_id = r.json().get("id", "created")
            SESSION["message"] = "Pin successfully created. Pinterest Pin ID: " + str(pin_id)
            return self.send_html(page(f'<h1 class="ok">Test Pin published!</h1><p>{html.escape(SESSION["message"])}</p><p><a href="/">Back to publisher</a></p>'))
        except Exception as e:
            SESSION["message"] = "Pin creation failed: " + str(e)[:600]
            return self.send_html(home(), 400)

    def log_message(self, fmt, *args):
        print(fmt % args)

if __name__ == "__main__":
    if not CLIENT_ID or not CLIENT_SECRET:
        print("Set PINTEREST_CLIENT_ID and PINTEREST_CLIENT_SECRET environment variables first.")
    print("Register this exact Pinterest Redirect URI:", REDIRECT_URI)
    print("Starting local demo at http://localhost:" + str(PORT))
    server = HTTPServer((HOST, PORT), Handler)
    threading.Timer(1.0, lambda: webbrowser.open("http://localhost:" + str(PORT))).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping demo.")
        server.server_close()
