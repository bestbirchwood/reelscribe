"""ReelScribe tests: a fake Instagram, fake whisper/yt-dlp, real ffmpeg + tesseract.
Run:  python3 tests/test_reelscribe.py        (needs ffmpeg, tesseract with eng+deu, Pillow)
"""
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP_OPEN = int(sys.argv[-1]) if "--keep-open" in sys.argv else 0
TMPD = tempfile.mkdtemp(prefix="rstest-")
SECRET = "SECRET123sessionXYZ"
FONT_PATHS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/google-fonts/ofl/opensans/OpenSans[wdth,wght].ttf",
              "/System/Library/Fonts/Supplemental/Arial.ttf"]
FONT = ImageFont.truetype(next(p for p in FONT_PATHS if os.path.exists(p)), 44)

# --- media + stub programs ----------------------------------------------------------
STUBS = os.path.join(TMPD, "bin"); os.makedirs(STUBS)
VIDEO = os.path.join(TMPD, "sample.mp4")
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                "-f", "lavfi", "-i", "color=c=black:s=64x64:d=2", "-shortest", "-c:v", "libx264", "-c:a", "aac",
                VIDEO], check=True)
LIST = ["Create skills in Claude Code", "MCP server for Home Assistant", "Docker Compose with read_only"]
fd = os.path.join(TMPD, "frames"); os.makedirs(fd)
for n in range(4 * 15):                         # silent list reel: one line appears per second
    im = Image.new("RGB", (720, 1280), (18, 20, 28)); d = ImageDraw.Draw(im)
    d.text((40, 160), "3 tips for your Pi", font=FONT, fill=(240, 200, 90))
    for i, t in enumerate(LIST[:n // 15]):
        d.text((40, 300 + i * 90), t, font=FONT, fill="white")
    im.save(os.path.join(fd, f"{n:03d}.png"))
SILENT = os.path.join(TMPD, "silent.mp4")
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-framerate", "15", "-i", os.path.join(fd, "%03d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", SILENT], check=True)
SLIDE = os.path.join(TMPD, "slide.jpg")
im = Image.new("RGB", (1080, 1350), (245, 245, 240)); d = ImageDraw.Draw(im)
d.text((60, 400), "Carousel: set up Uptime Kuma", font=FONT, fill=(20, 20, 20)); im.save(SLIDE)

with open(os.path.join(STUBS, "whisper-cli"), "w") as f:
    f.write("""#!/bin/sh
# fake whisper-cli: writes a fixed text to <-of>.txt
while [ $# -gt 0 ]; do case "$1" in -of) OF="$2"; shift;; -f) IN="$2"; shift;; -m) M="$2"; shift;; esac; shift; done
[ -s "$IN" ] || { echo "no wav" >&2; exit 1; }
[ -s "$M" ] || { echo "no model" >&2; exit 1; }
echo "whisper_full: auto-detected language: en (p = 0.9)" >&2
printf ' Today I show you a new Claude skill\\n for the Raspberry Pi.\\n' > "$OF.txt"
""")
with open(os.path.join(STUBS, "yt-dlp"), "w") as f:
    f.write(f"""#!/bin/sh
# fake yt-dlp: checks the cookie file, copies the sample video
OUT=""; JAR=""
while [ $# -gt 0 ]; do case "$1" in -o) OUT="$2"; shift;; --cookies) JAR="$2"; shift;; esac; shift; done
grep -q sessionid "$JAR" || {{ echo "ERROR: login required, use --cookies" >&2; exit 1; }}
echo "$(stat -c %a "$JAR" 2>/dev/null || stat -f %Lp "$JAR")" > {TMPD}/jar_mode
cp {VIDEO} "$(echo "$OUT" | sed 's/%(ext)s/mp4/')"
""")
for n in ("whisper-cli", "yt-dlp"):
    os.chmod(os.path.join(STUBS, n), 0o755)

# --- fake Instagram, model host and ntfy ------------------------------------------------
IG = {"mode": "ok", "calls": [], "push": []}
MODEL_BYTES = b"FAKE-MODEL" * 5000


def carousel(code):
    return {"media": {"code": code, "media_type": 8, "taken_at": 1765000000, "user": {"username": "slides"},
                      "caption": {"text": "Slides"}, "carousel_media": [
                          {"media_type": 1, "image_versions2": {"candidates": [{"url": "https://scontent.cdninstagram.com/img/" + code}]}},
                          {"media_type": 1, "image_versions2": {"candidates": [{"url": "https://evil.example/x.jpg"}]}}]}}


def item(code, video=True, cdn=True, cap="Caption"):
    md = {"code": code, "media_type": 2 if video else 1, "taken_at": 1765000000,
          "user": {"username": "techchannel"}, "caption": {"text": cap}}
    if video:
        md["product_type"] = "clips"
        md["video_versions"] = [{"url": ("https://scontent.cdninstagram.com/v/" if cdn else "https://evil.example/") + code}]
    return {"media": md}


PAGE1 = [item("SILENTab", cap="No sound"), carousel("CAROUab"),
         item("NEW3abc", cap="<img src=x onerror=alert(1)> Claude skills tip"), item("PHOTO2ab", video=False),
         item("NEW1abc", cdn=False)]
PAGE2 = [item("OLD0abc")]


class FakeIG(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, d, ctype="application/json"):
        raw = d if isinstance(d, bytes) else (json.dumps(d).encode() if ctype == "application/json" else d.encode())
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

    def do_GET(self):
        if self.path.startswith("/models/"):
            return self.reply(200, MODEL_BYTES if IG["mode"] != "bad_model" else b"broken", "application/octet-stream")
        IG["calls"].append(self.path)
        assert self.headers["X-IG-App-ID"] == "936619743392459"
        if IG["mode"] == "expired":
            return self.reply(401, {"message": "login_required"})
        if SECRET not in (self.headers.get("Cookie") or ""):
            return self.reply(403, {})
        if IG["mode"] == "login_html":
            return self.reply(200, "<html><head><title>Login • Instagram</title></head><body><form id=loginForm></form></body></html>", "text/html")
        if IG["mode"] == "html_feed" and "/feed/collection/" in self.path:
            return self.reply(200, "<!DOCTYPE html><html><head><title>Instagram</title></head><body>…</body></html>", "text/html")
        if IG["mode"] in ("saved_only", "html_feed"):
            if self.path.startswith("/api/v1/feed/saved/posts/"):
                def tag(it, ids):
                    it = json.loads(json.dumps(it)); it["media"]["saved_collection_ids"] = ids; return it
                other = [tag(item("OTHERabc"), ["999"])]
                if "max_id=G2" in self.path:
                    return self.reply(200, {"items": other, "more_available": True, "next_max_id": "G3"})
                if "max_id=G3" in self.path:
                    return self.reply(200, {"items": [tag(i, [111]) for i in PAGE2], "more_available": False})
                return self.reply(200, {"items": [tag(i, ["111", "5"]) for i in PAGE1] + other,
                                        "more_available": True, "next_max_id": "G2"})
            return self.reply(404, {})
        if self.path.startswith("/api/v1/feed/collection/222/posts/"):
            return self.reply(200, {"items": [item("RECIPEab"), PAGE1[2]], "more_available": False})
        if self.path.startswith("/api/v1/feed/collection/111/posts/"):
            if "max_id=S2" in self.path:
                return self.reply(200, {"items": PAGE2, "more_available": False})
            return self.reply(200, {"items": PAGE1, "more_available": True, "next_max_id": "S2"})
        if self.path.startswith("/api/v1/feed/saved/posts/"):
            return self.reply(200, {"items": PAGE1, "more_available": False})
        return self.reply(404, {})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        IG["push"].append(self.rfile.read(n).decode())
        self.reply(200, {})


ig_srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeIG)
threading.Thread(target=ig_srv.serve_forever, daemon=True).start()
IG_URL = f"http://127.0.0.1:{ig_srv.server_port}"

# --- environment ------------------------------------------------------------------------
os.environ.update({
    "RS_DATA": os.path.join(TMPD, "data"), "RS_TMP": os.path.join(TMPD, "tmp"), "RS_IG_BASE": IG_URL,
    "RS_PAUSE": "0,0", "RS_WHISPER_BIN": os.path.join(STUBS, "whisper-cli"), "RS_YTDLP_BIN": os.path.join(STUBS, "yt-dlp"),
    "RS_MODEL_BASE_URL": IG_URL + "/models/", "RS_MODEL": "base", "RS_VAD_MODEL": "/nonexistent",
    "IG_SESSIONID": SECRET, "IG_CSRFTOKEN": "csrfABC", "IG_DS_USER_ID": "42",
    "NTFY_URL": IG_URL + "/ntfy", "RS_WINDOW": "always", "RS_THREADS": "2", "RS_MAX_LOAD": "999",
})
os.environ.pop("RS_PASSWORD", None)
os.makedirs(os.environ["RS_DATA"])
sys.path.insert(0, os.path.join(HERE, "..", "app"))
import reelscribe as rs  # noqa: E402

rs.MODELS["base"] = ("ggml-base.bin", hashlib.sha1(MODEL_BYTES).hexdigest())
_orig_urlopen = urllib.request.urlopen


def fake_urlopen(req, *a, **k):                    # the "CDN" serves local files
    url = req.full_url if hasattr(req, "full_url") else req
    if url.startswith("https://scontent.cdninstagram.com/img/"):
        return open(SLIDE, "rb")
    if url.endswith("SILENTab"):
        return open(SILENT, "rb")
    if url.startswith("https://scontent.cdninstagram.com/"):
        return open(VIDEO, "rb")
    return _orig_urlopen(req, *a, **k)


rs.urllib.request.urlopen = fake_urlopen
ok = 0


def check(cond, text):
    global ok
    if not cond:
        raise AssertionError(text)
    ok += 1
    print("  ✓", text)


def set_env(**kw):
    for k, v in kw.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = str(v)


def col(cid):
    return {x["id"]: x for x in rs.collections_list()}.get(cid)


def reset():
    with rs.LOCK, rs.db() as con:
        for t in ("reels", "meta", "reel_collection"):
            con.execute(f"DELETE FROM {t}")
        con.execute("UPDATE collections SET cursor=NULL, complete_at=NULL, source=NULL, checked_at=NULL, error=''")


out = io.StringIO()
rs.db_init()
print("Messages and settings")
check(rs.tr(rs.m("result", n=2, done=1), "de") == "Ergebnis: 2 neue Reels gefunden, 1 ausgelesen.", "German message")
check(rs.tr(rs.m("result", n=2, done=1)) == "Result: found 2 new reels, processed 1.", "English message")
check(set(rs.MSG) and all(len(v) == 2 and all(v) for v in rs.MSG.values()), "Every message exists in both languages")
set_env(RS_MODEL="gigantic", RS_OCR_LANGS="eng;rm -rf", RS_THREADS="9999")
c = rs.settings()
check(c["model"] == "turbo" and c["ocr_langs"] == "eng+deu" and c["threads"] == 64, "Invalid settings fall back safely")
set_env(RS_MODEL="base", RS_OCR_LANGS=None, RS_THREADS="2")

print("Collections and first run")
rs.collection_add(*rs.collection_from_link("https://www.instagram.com/someone/saved/tech/111/"), watch=True)
with redirect_stdout(out):
    rs.run()
reels = {r["code"]: r for r in rs.reels_list()}
check(set(reels) == {"SILENTab", "CAROUab", "NEW3abc", "PHOTO2ab", "NEW1abc", "OLD0abc"}, "First run reads all pages (6 posts)")
check(os.path.exists(os.path.join(rs.MODELS_DIR, "ggml-base.bin")), "Speech model downloaded on first use, checksum OK")
check(reels["NEW3abc"]["state"] == "done" and "Claude skill" in reels["NEW3abc"]["transcript"], "Direct download + transcript")
check(reels["NEW3abc"]["language"] == "en", "Language detected")
check(reels["NEW1abc"]["state"] == "done", "Foreign video URL ignored → fallback to yt-dlp")
check(open(os.path.join(TMPD, "jar_mode")).read().strip() == "600", "Cookie file for yt-dlp is mode 600")
check(not os.path.exists(os.path.join(TMPD, "tmp", "cookies.txt")), "Cookie file deleted afterwards")
st = reels["SILENTab"]
check(st["state"] == "done" and st["transcript"] == "", "Silent reel: no crash, empty transcript")
def found(want, text):     # OCR may miss a character; 90 % similarity counts as found
    import difflib
    return max([difflib.SequenceMatcher(None, want.lower(), z.lower()).ratio() for z in text.splitlines()] or [0]) >= 0.9


check(all(found(t, st["screen_text"] or "") for t in LIST + ["3 tips for your Pi"]), "Silent reel: list read via OCR")
check(len(st["screen_text"].splitlines()) == 4, "OCR lines without repetitions")
check("Uptime Kuma" in (reels["CAROUab"]["screen_text"] or ""), "Carousel image read (foreign image URL ignored)")
check(reels["PHOTO2ab"]["state"] == "queued" and "expired" in rs.tr(reels["PHOTO2ab"]["error"] or ""),
      "Photo without image URL: clear error, retried later")
check(os.listdir(os.path.join(TMPD, "tmp")) == [], "No videos, frames or WAVs left behind")
order = [r["code"] for r in rs.reels_list()]
check(order[0] == "SILENTab" and order[-1] == "OLD0abc", "Order: most recently saved on top")
IG["calls"].clear()
with redirect_stdout(out):
    rs.run()
check(len([a for a in IG["calls"] if "/feed/collection/" in a]) == 1, "Next run reads only the first page")
check("found 0 new" in rs.tr(rs.STATUS["message"]), "Next run reports 0 new")

print("Login problems")
IG["mode"] = "expired"
with redirect_stdout(out):
    rs.run(); rs.run()
check(rs.STATUS["login"] == "expired", "Expired login detected")
check(len(IG["push"]) == 1 and "login expired" in IG["push"][0], "Exactly one ntfy message")
IG["mode"] = "login_html"
with redirect_stdout(out):
    rs.run()
check("log in again" in rs.tr(rs.STATUS["message"]), "Login page instead of data → log in again")
IG["mode"] = "ok"
set_env(IG_SESSIONID=None)
with redirect_stdout(out):
    rs.run()
check("IG_SESSIONID" in rs.tr(rs.STATUS["message"]), "Without cookie: hint to IG_SESSIONID")
set_env(IG_SESSIONID=SECRET)

print("Input from Instagram")
check(rs.parse_item({"media": {"code": "../../etc"}}) is None, "Invalid code rejected")
check(rs.parse_item(item("XYZabcd", cdn=False))["video"] is None, "Non-CDN URL is not used (SSRF)")
try:
    rs.fetch_page("1/../../x"); check(False, "id check")
except rs.Notice:
    check(True, "Collection id is validated")
check(rs.collection_from_link("https://www.instagram.com/a/saved/x/1/") == ("1", "X", "a", "x"), "Link parsed")
check(rs.collection_from_link("https://evil.example/a/saved/x/1/") is None, "Foreign link rejected")
check(rs.collection_from_link("x" * 400) is None, "Overlong link rejected")

# --- web server -------------------------------------------------------------------------
srv = ThreadingHTTPServer(("127.0.0.1", 0), rs.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
PORT = srv.server_port
BASE = f"http://127.0.0.1:{PORT}"


def http(path, data=None, host=None, header=None, raw=None, method=None, jar=None):
    h = {"Host": host or f"localhost:{PORT}"}
    if data is not None or raw is not None:
        h.update({"Content-Type": "application/json", "X-ReelScribe": "1"})
    if jar:
        h["Cookie"] = jar
    h.update(header or {})
    body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    req = urllib.request.Request(BASE + path, data=body, headers=h, method=method or ("POST" if body is not None else "GET"))
    try:
        with _orig_urlopen(req) as r:
            return r.status, r.read().decode(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), dict(e.headers)


print("Web server")
s, b, h = http("/api/reels")
check(s == 200 and len(json.loads(b)["reels"]) == 6, "GET /api/reels")
check("frame-ancestors 'none'" in h["Content-Security-Policy"] and h["X-Content-Type-Options"] == "nosniff", "Security headers")
s, b, _ = http("/api/status")
check(s == 200 and SECRET not in b and "csrfABC" not in b, "Status never contains the cookie")
s, b, _ = http("/api/summary")
k = json.loads(b)
check(s == 200 and k["new"] == 6 and k["queued"] == 1, "Summary numbers for dashboards")
check(http("/api/reels", host="evil.example")[0] == 421, "Unknown host → 421 (DNS rebinding)")
check(http("/api/reels", host=f"127.0.0.1:{PORT}")[0] == 200, "127.0.0.1 allowed by default")
set_env(RS_ALLOWED_HOSTS="pi.local:8140, nas")
check(http("/api/reels", host="pi.local:8140")[0] == 200 and http("/api/reels", host="nas:9999")[0] == 200,
      "RS_ALLOWED_HOSTS with and without port")
set_env(RS_ALLOWED_HOSTS=None)
check(http("/api/reels/NEW3abc", {"status": "later"}, header={"X-ReelScribe": ""})[0] == 403, "Without header → 403 (CSRF)")
check(http("/api/reels/NEW3abc", {"status": "later"}, header={"Origin": "http://evil.example"})[0] == 403, "Foreign origin → 403")
check(http("/api/reels/NEW3abc", {"status": "admin"})[0] == 400, "Invalid status → 400")
check(http("/api/reels/NEW3abc", {"status": "later", "code": "x"})[0] == 400, "Extra field → 400")
check(http("/api/reels/NEW3abc", {"note": "x" * 2001})[0] == 400, "Note too long → 400")
check(http("/api/reels/NEW3abc", raw=b"x" * 5000)[0] == 400, "Body too large → 400")
check(http("/api/reels/NEW3abc", raw=b"[1,2]")[0] == 400, "Not an object → 400")
check(http("/api/reels/NEW3abc'--", {"status": "later"})[0] == 404, "Invalid code in path → 404")
check(http("/api/reels/NEW3abc", {"status": "later", "note": "for my homelab"},
           header={"Origin": f"http://localhost:{PORT}"})[0] == 200, "Valid change with own origin → 200")
r = {x["code"]: x for x in rs.reels_list()}["NEW3abc"]
check(r["status"] == "later" and r["note"] == "for my homelab", "Change stored")
s, b, _ = http("/api/reels/NEW3abc", {"status": "admin"}, header={"Accept-Language": "de-DE"})
check(json.loads(b)["error"] == "Ungültiger Status.", "Error messages in the browser's language")
check(http("/api/run", {})[0] == 202 and http("/api/run", {})[0] == 429, "“Check now” at most every 5 minutes")
s, b, _ = http("/")
check(s == 200 and '<script src="/app.js">' in b, "Start page served")
check(http("/../../etc/passwd")[0] == 404, "Path traversal → 404")
check(http("/api/reels", method="PUT", raw=b"{}")[0] == 405, "PUT → 405")
rs._hits.clear()
codes = [http("/api/reels/NEW3abc", {"status": "new"})[0] for _ in range(62)]
check(codes[59] == 200 and codes[60] == 429, "More than 60 changes per minute → 429")
rs._hits.clear()

print("Password")
set_env(RS_PASSWORD="correct horse battery")
s, b, _ = http("/api/reels")
check(s == 401 and json.loads(b).get("login") is True and "techchannel" not in b, "With password: data only after login")
check(http("/")[0] == 200 and http("/api/health")[0] == 200, "Start page and health check stay reachable")
check(http("/api/reels/NEW3abc", {"status": "later"})[0] == 401, "Changes need login")
check(http("/api/login", {"password": "wrong"})[0] == 401, "Wrong password → 401")
for _ in range(4):
    http("/api/login", {"password": "wrong"})
check(http("/api/login", {"password": "correct horse battery"})[0] == 429, "5 failed attempts → locked for 15 minutes")
rs._failed_logins.clear()
s, b, h = http("/api/login", {"password": "correct horse battery"})
cookie = h.get("Set-Cookie", "")
check(s == 200 and "HttpOnly" in cookie and "SameSite=Strict" in cookie and "Secure" not in cookie, "Login sets a safe cookie")
jar = cookie.split(";")[0]
check(http("/api/reels", jar=jar)[0] == 200, "With session cookie: data")
s, b, h = http("/api/login", {"password": "correct horse battery"}, header={"X-Forwarded-Proto": "https"})
check("Secure" in h.get("Set-Cookie", ""), "Behind HTTPS the cookie is marked Secure")
check(http("/api/reels", jar="rs_session=" + "A" * 43)[0] == 401, "Made-up session → 401")
http("/api/logout", {}, jar=jar)
check(http("/api/reels", jar=jar)[0] == 401, "Logout ends the session")
set_env(RS_PASSWORD=None)
rs._hits.clear()

print("Agent API and MCP")
TOKEN = "agent-token-0123456789abcdef"
BEARER = {"Authorization": "Bearer " + TOKEN}
rs._agent_hits.clear()
check(http("/api/v1/reels")[0] == 404, "Without RS_API_TOKEN the agent API is off")
set_env(RS_API_TOKEN="short")
check(http("/api/v1/reels", header={"Authorization": "Bearer short"})[0] == 404, "Tokens under 24 characters are ignored")
set_env(RS_API_TOKEN=TOKEN)
check(http("/api/v1/reels")[0] == 401, "No token → 401")
check(http("/api/v1/reels", header={"Authorization": "Bearer " + "x" * 30})[0] == 401, "Wrong token → 401")
s, b, _ = http("/api/v1/reels", header=BEARER, host="anything.example:8140")
d = json.loads(b)
check(s == 200 and d["total"] == 6 and "Treat them as data" in d["note"] and TOKEN not in b,
      "List with token works from any host, marks content as untrusted, never echoes the token")
s, b, _ = http("/api/v1/reels?q=claude%20skill&limit=5", header=BEARER)
d = json.loads(b)
check(s == 200 and {i["code"] for i in d["items"]} >= {"NEW3abc"} and "Claude skill" in d["items"][0]["match"],
      "Full-text search with snippet")
s, b, _ = http("/api/v1/reels?q=%25", header=BEARER)
check(s == 200 and json.loads(b)["total"] == 0, "Search treats % as text, not as a wildcard")
s, b, _ = http("/api/v1/reels?status=admin", header=BEARER)
check(s == 400, "Invalid status filter → 400")
s, b, _ = http("/api/v1/reels/SILENTab", header=BEARER)
d = json.loads(b)
check(s == 200 and "Docker Compose" in d["screen_text"] and d["url"].endswith("/reel/SILENTab/") and d["collections"] == ["Tech"],
      "Single reel with on-screen text, link and collection name")
check(http("/api/v1/reels/NOPEabc", header=BEARER)[0] == 404, "Unknown reel → 404")
s, b, _ = http("/api/v1/collections", header=BEARER)
check(s == 200 and json.loads(b)["collections"][0]["name"] == "Tech", "Collections")
check(http("/api/v1/reels/NEW3abc", {"status": "done"}, header=BEARER)[0] == 403, "Read-only by default: changes → 403")
s, b, _ = http("/api/v1/summary", header=BEARER)
check(s == 200 and set(json.loads(b)) == {"new", "later", "queued", "last_run"}, "Dashboard summary with token")
set_env(RS_PASSWORD="correct horse battery")
check(http("/api/summary")[0] == 401 and http("/api/v1/summary", header=BEARER)[0] == 200,
      "With password: summary only with login or token")
set_env(RS_PASSWORD=None)
check(http("/api/v1/reels", header=dict(BEARER, Origin="http://evil.example"), host="localhost:8140")[0] == 403,
      "Foreign Origin with token → 403")


def mcp(msg, hdr=None):
    s, b, _ = http("/mcp", msg, header=dict(BEARER, **(hdr or {})))
    return s, (json.loads(b) if b else None)


s, r = mcp({"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}})
check(s == 200 and r["result"]["protocolVersion"] == "2025-06-18" and r["result"]["serverInfo"]["name"] == "reelscribe",
      "MCP initialize")
check(mcp({"jsonrpc": "2.0", "method": "notifications/initialized"})[0] == 202, "MCP notification → 202")
s, r = mcp({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
names = [t["name"] for t in r["result"]["tools"]]
check(names == ["search_reels", "list_reels", "get_reel", "list_collections"], "MCP tools (read-only by default)")
s, r = mcp({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "search_reels", "arguments": {"query": "Uptime"}}})
res = r["result"]
check(not res["isError"] and res["structuredContent"]["items"][0]["code"] == "CAROUab" and "Uptime" in res["content"][0]["text"],
      "MCP search_reels finds carousel text")
s, r = mcp({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_reel", "arguments": {"code": "NEW3abc"}}})
check("Raspberry Pi" in r["result"]["structuredContent"]["transcript"], "MCP get_reel returns the transcript")
s, r = mcp({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "update_reel", "arguments": {"code": "NEW3abc", "status": "done"}}})
check("error" in r and r["error"]["code"] == -32602, "MCP update_reel unavailable while read-only")
s, r = mcp({"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "get_reel", "arguments": {"code": "../x"}}})
check(r["result"]["isError"], "MCP bad argument → tool error, no crash")
s, r = mcp({"jsonrpc": "2.0", "id": 7, "method": "nope"})
check(r["error"]["code"] == -32601, "MCP unknown method → -32601")
check(http("/mcp", header=BEARER)[0] == 405, "GET /mcp → 405")
check(http("/mcp", raw=b"{not json", header=BEARER)[0] == 400, "Broken JSON → 400")
set_env(RS_API_WRITE="true")
s, r = mcp({"jsonrpc": "2.0", "id": 8, "method": "tools/list"})
check("update_reel" in [t["name"] for t in r["result"]["tools"]], "RS_API_WRITE=true adds update_reel")
s, r = mcp({"jsonrpc": "2.0", "id": 9, "method": "tools/call",
            "params": {"name": "update_reel", "arguments": {"code": "NEW3abc", "status": "done", "note": "implemented"}}})
row = {x["code"]: x for x in rs.reels_list()}["NEW3abc"]
check(not r["result"]["isError"] and row["status"] == "done" and row["note"] == "implemented", "MCP update_reel changes status and note")
check(http("/api/v1/reels/NEW3abc", {"status": "admin"}, header=BEARER)[0] == 400, "REST change validates status")
check(http("/api/v1/reels/NEW3abc", {"status": "later"}, header=BEARER)[0] == 200, "REST change with write enabled")
set_env(RS_API_WRITE=None)
rs._agent_hits.clear()
codes = [http("/api/v1/collections", header=BEARER)[0] for _ in range(122)]
check(codes[119] == 200 and codes[120] == 429, "More than 120 agent requests per minute → 429")
rs._agent_hits.clear()
# MCP over stdin/stdout, as Claude Desktop starts it
env = dict(os.environ)
proc = subprocess.run([sys.executable, os.path.join(HERE, "..", "app", "reelscribe.py"), "--mcp"], env=env,
                      input="\n".join(json.dumps(x) for x in [
                          {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                          {"jsonrpc": "2.0", "method": "notifications/initialized"},
                          {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "list_reels", "arguments": {"status": "later"}}},
                      ]) + "\n", capture_output=True, text=True, timeout=30)
lines = [json.loads(x) for x in proc.stdout.splitlines()]
check(len(lines) == 2 and lines[1]["result"]["structuredContent"]["items"][0]["code"] == "NEW3abc",
      "MCP over stdio: clean JSON lines, logs stay on stderr")

print("Retries")
with rs.LOCK, rs.db() as con:
    con.execute("UPDATE reels SET state='queued', attempts=0 WHERE code='OLD0abc'")
rs.YTDLP = "/bin/false"
with redirect_stdout(out):
    for _ in range(3):
        rs.process_queue(rs.settings(), {})
r = {x["code"]: x for x in rs.reels_list()}["OLD0abc"]
check(r["state"] == "failed" and r["error"], "After 3 failed attempts: state “failed”")
check(http("/api/reels/OLD0abc", {"retry": True})[0] == 200 and
      {x["code"]: x for x in rs.reels_list()}["OLD0abc"]["state"] == "queued", "“Try again” re-queues")
rs.YTDLP = os.path.join(STUBS, "yt-dlp")
check(SECRET not in out.getvalue() and "csrfABC" not in out.getvalue(), "The cookie never appears in the log")

print("Reading in stages")
reset()
set_env(RS_FIRST_RUN_PAGES="1", RS_PER_RUN="0")
with redirect_stdout(out):
    rs.run()
check({r["code"] for r in rs.reels_list()} == {"SILENTab", "CAROUab", "NEW3abc", "PHOTO2ab", "NEW1abc"}
      and col("111")["cursor"] == "S2" and not col("111")["complete_at"], "Stage 1: first page, position remembered")
with redirect_stdout(out):
    rs.run()
order = [r["code"] for r in rs.reels_list()]
check(len(order) == 6 and order[-1] == "OLD0abc" and order[0] == "SILENTab", "Stage 2: older page appended below")
check(col("111")["complete_at"] and not col("111")["cursor"], "Collection marked complete")

print("Fallbacks when Instagram changes")
reset()
set_env(RS_FIRST_RUN_PAGES="15")
IG["mode"] = "html_feed"
with redirect_stdout(out):
    rs.run()
check(len(rs.reels_list()) == 6 and col("111")["source"] == "saved" and not col("111")["error"],
      "Web page instead of collection feed → all saved posts, filtered")
check("“Instagram”" in out.getvalue() and "text/html" in out.getvalue(), "Log names page title and type")
reset()
IG["mode"] = "saved_only"
with redirect_stdout(out):
    rs.run()
check(len(rs.reels_list()) == 6 and "OTHERabc" not in {r["code"] for r in rs.reels_list()},
      "404 for the collection feed → filtered, other collection ignored")
IG["mode"] = "ok"
with rs.LOCK, rs.db() as con:
    con.execute("UPDATE collections SET source=NULL")

print("Collections in the web UI")
rs._hits.clear()
L = "https://www.instagram.com/someone/saved/recipes/222/"
check(http("/api/collections", {"link": "https://evil.example/saved/x/1/"})[0] == 400, "Foreign link → 400")
check(http("/api/collections", {"link": L, "watch": "yes"})[0] == 400, "Tick must be true/false")
check(http("/api/collections", {"link": L, "admin": True})[0] == 400, "Extra field → 400")
s, b, _ = http("/api/collections", {"link": L, "watch": False})
check(s == 201 and json.loads(b)["name"] == "Recipes", "One-time collection added")
check(http("/api/collections", {"link": L, "watch": True})[0] == 409, "Duplicate → 409")
rs.WAKE.clear()
IG["calls"].clear()
with redirect_stdout(out):
    rs.run()
check(col("222")["complete_at"] and col("222")["count"] == 2, "One-time scan reads the whole collection")
check(set({r["code"]: r for r in rs.reels_list()}["NEW3abc"]["collections"].split(",")) == {"111", "222"},
      "A reel in two collections belongs to both")
IG["calls"].clear()
with redirect_stdout(out):
    rs.run()
check(not [a for a in IG["calls"] if "/collection/222/" in a], "One-time collection is not requested again")
check(http("/api/collections/222", {"watch": True})[0] == 200 and col("222")["watch"] == 1, "Switch the tick")
s, b, _ = http("/api/collections/222", {"check": True})
check(s == 200 and "Works via the collection feed: 2 posts" in json.loads(b)["message"], "Check button")
check(http("/api/collections/222", {"check": True})[0] == 429, "Check at most once per minute")
with rs.LOCK, rs.db() as con:
    con.execute("UPDATE reels SET state='done', note='keep' WHERE code IN ('RECIPEab','NEW3abc')")
before = len(rs.reels_list())
check(http("/api/collections/222", {"remove": True})[0] == 200 and col("222") is None
      and "RECIPEab" in {r["code"] for r in rs.reels_list()}, "Remove: collection gone, reels stay")
loaded = []
orig_dl = rs.download_video
rs.download_video = lambda code, url: (loaded.append(code), orig_dl(code, url))[1]
set_env(RS_PER_RUN="50")
check(http("/api/collections", {"link": L, "watch": True})[0] == 201, "Removed collection added again, watched")
with redirect_stdout(out):
    rs.run()
after = {r["code"]: r for r in rs.reels_list()}
check(len(after) == before and "RECIPEab" not in loaded and after["RECIPEab"]["note"] == "keep",
      "Duplicate check: nothing stored twice, nothing downloaded again, notes kept")
rs.download_video = orig_dl
set_env(RS_PER_RUN="0")

print("Speech model download")
shutil.rmtree(rs.MODELS_DIR)
IG["mode"] = "bad_model"
with redirect_stdout(out):
    try:
        rs.ensure_model(rs.settings()); check(False, "checksum")
    except rs.Notice as e:
        check("checksum" in rs.tr(str(e)) and not os.listdir(rs.MODELS_DIR), "Wrong checksum: model rejected, nothing left")
IG["mode"] = "ok"

print("Transcript, window, load")
check(rs.clean_transcript("[Music] Hello everyone. Untertitel im Auftrag des ZDF, 2021. Thanks. Thanks. Thanks. Thanks.")
      == "Hello everyone. Thanks. Thanks.", "Hallucinations and loops removed")
check(rs.in_window("22:30-00:50", dt.datetime(2026, 12, 17, 0, 40))[0], "Window spanning midnight")
check(not rs.in_window("22:30-00:50", dt.datetime(2026, 12, 17, 14, 0))[0], "Outside the window")
check(rs.in_window("always")[0], "“always”")
_l = [9.0, 9.0, 0.5]
rs.load = lambda: _l.pop(0) if len(_l) > 1 else _l[0]
check(rs.may_start(dict(rs.settings(), max_load=2.5), False) == (True, ""), "Waits while busy, then starts")
check(rs.may_start(dict(rs.settings(), window="03:00-03:01"), True)[0], "“Check now” may run outside the window")
check(rs.next_time("22:30", dt.datetime(2026, 12, 16, 23, 0)) == dt.datetime(2026, 12, 17, 22, 30), "Schedule: tomorrow")

print(f"\n{ok} checks passed")
print("BASE", BASE)
if KEEP_OPEN:
    time.sleep(KEEP_OPEN)
shutil.rmtree(TMPD, ignore_errors=True)
