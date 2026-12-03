"""Mock router admin UI for the Wi-Fi lab ("LabNet AX1800", a fictional model). Runs in namespace nwwr at 192.168.60.1.
  :80   login page, Wi-Fi settings page, configuration export, single-setting save with read-back
  :8080 /blob  a stream of bytes for the speed test (no login)
The admin password lives in ~/.nw-wifi/router-password (outside the repo). Every save re-applies the lab radio model.
"""
import http.server, json, secrets, socketserver, threading, html, time, urllib.parse
from pathlib import Path
import radio_model

HERE = Path(__file__).resolve().parent
STATE = HERE / "router_state.json"
PASSWORD = (Path.home() / ".nw-wifi" / "router-password").read_text().strip()
SESSIONS = set()
FIELDS = {
    "band_5ghz": ("5 GHz band", ["Enabled", "Disabled"]),
    "channel_24ghz": ("2.4 GHz channel", ["Auto", "1", "6", "11"]),
    "width_24ghz": ("2.4 GHz channel width", ["20 MHz", "40 MHz"]),
    "mode_24ghz": ("2.4 GHz radio mode", ["802.11b/g", "802.11b/g/n", "All (b/g/n/ax)"]),
    "channel_5ghz": ("5 GHz channel", ["Auto", "36", "44", "149"]),
    "width_5ghz": ("5 GHz channel width", ["Auto", "20 MHz", "40 MHz", "80 MHz"]),
    "tx_power": ("Transmit power", ["100%", "75%", "50%"]),
}
LOG = HERE / "router_audit.log"

def state(): return json.loads(STATE.read_text())

def page(title, body):
    return f"<!doctype html><html><head><title>{title}</title><style>body{{font-family:sans-serif;margin:24px;max-width:720px}}label{{display:block;margin:10px 0}}table td{{padding:4px 12px}}</style></head><body><h1>LabNet AX1800</h1><h2>{title}</h2>{body}</body></html>".encode()

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def authed(self):
        c = self.headers.get("Cookie", "")
        return any(p.strip().startswith("sid=") and p.strip()[4:] in SESSIONS for p in c.split(";"))
    def send(self, code, body, ctype="text/html", extra=None):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def redirect(self, to, extra=None):
        self.send_response(303); self.send_header("Location", to)
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers()
    def do_GET(self):
        if self.path in ("/", "/login"):
            return self.send(200, page("Log in", '<form method="post" action="/login"><label>Admin password <input type="password" name="password" id="password"></label><button id="login">Log in</button></form>'))
        if not self.authed(): return self.redirect("/login")
        if self.path == "/wifi":
            s = state()
            rows = "".join(f'<tr><td>{lab}</td><td id="v-{k}">{html.escape(s[k])}</td><td><form method="post" action="/wifi/save"><input type="hidden" name="field" value="{k}"><select name="value" id="sel-{k}">' +
                           "".join(f'<option{" selected" if o == s[k] else ""}>{o}</option>' for o in opts) + f'</select> <button id="save-{k}">Save</button></form></td></tr>'
                           for k, (lab, opts) in FIELDS.items())
            fixed = '<tr><td>Network name (SSID)</td><td>LabNet-Home (not shown to tools)</td><td>—</td></tr><tr><td>Security</td><td>WPA2/WPA3</td><td>—</td></tr><tr><td>Firmware</td><td>1.4.2</td><td>—</td></tr>'
            return self.send(200, page("Wireless settings", f'<table>{rows}{fixed}</table><p><a href="/backup" id="backup">Export configuration</a> · <a href="/reboot">Reboot</a> · <a href="/reset">Factory reset</a></p>'))
        if self.path == "/backup":
            return self.send(200, json.dumps({"model": "LabNet AX1800", "firmware": "1.4.2", "wireless": state()}, indent=2).encode(), "application/json",
                             {"Content-Disposition": 'attachment; filename="labnet-ax1800-config.json"'})
        if self.path in ("/reboot", "/reset"):
            return self.send(200, page("Not available in the lab", "<p>This lab never reboots or resets.</p>"))
        self.send(404, b"")
    def do_POST(self):
        form = urllib.parse.parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
        if self.path == "/login":
            if form.get("password", [""])[0] == PASSWORD:
                sid = secrets.token_hex(16); SESSIONS.add(sid)
                return self.redirect("/wifi", {"Set-Cookie": f"sid={sid}; HttpOnly; Path=/"})
            return self.send(401, page("Log in", "<p>Wrong password.</p>"))
        if not self.authed(): return self.redirect("/login")
        if self.path == "/wifi/save":
            field, value = form["field"][0], form["value"][0]
            if field not in FIELDS or value not in FIELDS[field][1]: return self.send(400, b"bad setting")
            s = state(); old = s[field]; s[field] = value; STATE.write_text(json.dumps(s, indent=1))
            band, mbps = radio_model.apply()
            with LOG.open("a") as f: f.write(json.dumps({"field": field, "old": old, "new": value}) + "\n")
            return self.redirect("/wifi")
        self.send(404, b"")

class Bucket:
    """One token bucket shared by every download, refilled at the rate in link.json (re-read each refill)."""
    def __init__(self): self.lock = threading.Lock(); self.tokens = 0.0; self.t = time.monotonic()
    def take(self, n):
        while True:
            with self.lock:
                now = time.monotonic()
                bps = json.loads((HERE / "link.json").read_text())["shaped_mbps"] * 1e6 / 8
                self.tokens = min(self.tokens + (now - self.t) * bps, bps * 0.05)   # 50 ms of burst
                self.t = now
                if self.tokens >= n: self.tokens -= n; return
                wait = (n - self.tokens) / bps
            time.sleep(min(wait, 0.05))
BUCKET = Bucket()

class Blob(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        chunk = b"\0" * 16384
        self.send_response(200); self.send_header("Content-Type", "application/octet-stream"); self.end_headers()
        try:
            for _ in range(65000):   # up to ~1 GB; the client stops early
                BUCKET.take(len(chunk)); self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

class T(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True

if __name__ == "__main__":
    radio_model.apply()
    threading.Thread(target=T(("192.168.60.1", 8080), Blob).serve_forever, daemon=True).start()
    print("router up", flush=True)
    T(("192.168.60.1", 80), H).serve_forever()
