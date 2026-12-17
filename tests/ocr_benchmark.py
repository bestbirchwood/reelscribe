"""OCR benchmark: builds 7 difficult test reels and measures how many expected lines ReelScribe recognises.
Run: python3 tests/ocr_benchmark.py app [-v] [--regenerate]   (needs Pillow and tesseract)
"""
import difflib, json, os, random, re, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFont, ImageFilter

APP = sys.argv[1]
OUT = "/tmp/ocrbench"
FONT = next(p for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/google-fonts/ofl/opensans/OpenSans[wdth,wght].ttf"] if os.path.exists(p))
W, H, FPS = 720, 1280, 15
random.seed(7)


def font(px):
    return ImageFont.truetype(FONT, px)


def hintergruende(art, n=8):
    bgs = []
    for i in range(n):
        if art == "dunkel":
            im = Image.new("RGB", (W, H), (18, 20, 28))
        elif art == "bunt":
            noise = Image.effect_noise((W // 4, H // 4), 70).resize((W, H))
            grad = Image.linear_gradient("L").resize((W, H)).rotate(i * 25)
            im = Image.merge("RGB", (noise, grad, Image.new("L", (W, H), 110)))
        elif art == "foto":   # weiche Flecken wie ein unscharfes Foto
            im = Image.new("RGB", (W, H), (120, 110, 100)); d = ImageDraw.Draw(im)
            for _ in range(40):
                x, y, r = random.randrange(W), random.randrange(H), random.randrange(40, 200)
                d.ellipse((x - r, y - r, x + r, y + r), fill=tuple(random.randrange(40, 230) for _ in range(3)))
            im = im.filter(ImageFilter.GaussianBlur(25))
        elif art == "hell":
            im = Image.new("RGB", (W, H), (236, 233, 225))
        bgs.append(im)
    return bgs


def reel(name, art, schritte, dauer_s, stil):
    """schritte: Liste von (start_s, ende_s, [zeilen]) – Text, der in diesem Zeitraum zu sehen ist."""
    pfad = os.path.join(OUT, name + ".mp4")
    if os.path.exists(pfad) and "--regenerate" not in sys.argv:
        return pfad
    bgs = hintergruende(art)
    fd = os.path.join(OUT, name + "_frames"); os.makedirs(fd, exist_ok=True)
    for n in range(int(dauer_s * FPS)):
        t = n / FPS
        im = bgs[(n // 3) % len(bgs)].copy() if art in ("bunt",) else bgs[0].copy()
        d = ImageDraw.Draw(im)
        for s, e, zeilen in schritte:
            if s <= t < e:
                y = stil.get("y", 300)
                for z in zeilen:
                    if stil.get("karte"):
                        d.rectangle((30, y - 10, W - 30, y + stil["px"] + 14), fill=(250, 248, 240))
                    d.text((stil.get("x", 40), y), z, font=font(stil["px"]), fill=stil["farbe"],
                           stroke_width=stil.get("rand", 0), stroke_fill="black")
                    y += int(stil["px"] * 1.7)
        im.save(os.path.join(fd, f"{n:05d}.png"))
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i",
                    os.path.join(fd, "%05d.png"), "-c:v", "libx264", "-crf", "28", "-pix_fmt", "yuv420p", pfad], check=True)
    subprocess.run(["rm", "-rf", fd])
    return pfad


def aufbau(zeilen, start, pro):   # Liste baut sich Zeile für Zeile auf
    return [(start + i * pro, start + (i + 1) * pro if i < len(zeilen) - 1 else 999, zeilen[:i + 1]) for i in range(len(zeilen))]


L1 = ["5 Claude Skills für Entwickler", "Skills in Claude Code anlegen", "MCP-Server für Home Assistant",
      "Docker Compose mit read_only", "Pi-hole Gruppen pro Gerät", "ntfy für Push-Nachrichten"]
L2 = ["Mein Homelab-Setup 2026", "Raspberry Pi 5 mit NVMe", "Proxmox auf einem Mini-PC", "Uptime Kuma als Monitoring"]
L3 = ["Prompt: Erkläre mir den Code", "Zeile für Zeile auf Deutsch", "und schlage Tests mit pytest vor"]
L4 = ["Tool des Tages: Paperless-ngx"]
L5 = ["git worktree add ../feature", "claude --resume", "docker compose logs -f --tail 50"]
L6 = ["Tipp 1: Backups mit restic", "Tipp 2: Updates mit Watchtower", "Tipp 3: Reverse Proxy mit Caddy",
      "Tipp 4: Fail2ban aktivieren"]
L7 = ["Am Ende: Link in der Bio", "Vollständige Anleitung auf GitHub"]

FAELLE = [
    ("a_clean_list", "dunkel", aufbau(L1, 0, 1.0), 7, {"px": 40, "farbe": "white"}, L1),
    ("b_white_on_busy", "bunt", [(0, 99, L2)], 4, {"px": 44, "farbe": "white", "rand": 3}, L2),
    ("c_small_on_busy", "bunt", [(0, 99, L3)], 4, {"px": 26, "farbe": "white", "rand": 2}, L3),
    ("d_yellow_on_photo", "foto", [(0, 99, L4)], 3, {"px": 52, "farbe": (255, 214, 0), "rand": 2, "y": 520}, L4),
    ("e_code_card", "foto", [(0, 99, L5)], 3, {"px": 28, "farbe": (25, 25, 25), "karte": True, "y": 420}, L5),
    ("f_fast_list", "dunkel", [(i * 0.6, i * 0.6 + 0.6, [z]) for i, z in enumerate(L6)], 3, {"px": 42, "farbe": "white", "y": 560}, L6),
    ("g_text_at_end", "bunt", [(84, 99, L7)], 90, {"px": 40, "farbe": "white", "rand": 3, "y": 600}, L7),
]


def bewerten(soll, ist):
    ist_zeilen = [z for z in ist.splitlines() if z.strip()]
    def norm(s): return re.sub(r"\s+", " ", s.strip().lower())
    treffer, aehnl = 0, []
    for s in soll:
        best = max([difflib.SequenceMatcher(None, norm(s), norm(i)).ratio() for i in ist_zeilen] or [0])
        aehnl.append(best)
        treffer += best >= 0.9
    muell = sum(1 for i in ist_zeilen if max([difflib.SequenceMatcher(None, norm(i), norm(s)).ratio() for s in soll] or [0]) < 0.6)
    return treffer, sum(aehnl) / len(aehnl), muell


def main():
    os.makedirs(OUT, exist_ok=True)
    os.environ.update({"RS_DATA": os.path.join(OUT, "data"), "RS_TMP": os.path.join(OUT, "tmp")})
    os.makedirs(os.environ["RS_DATA"], exist_ok=True)
    cfg = json.loads(os.environ.get("RS_BENCH_CFG", "{}"))
    json.dump(cfg, open(os.path.join(os.environ["RS_DATA"], "config.json"), "w"))
    sys.path.insert(0, APP)
    import reelscribe as rw
    ges_t, ges_s, ges_m, ges_z = 0, 0, 0, 0
    print(f"{'Case':16} {'Lines':>7} {'Sim.':>6} {'Junk':>5} {'Time':>6}")
    for name, art, schritte, dauer, stil, soll in FAELLE:
        v = reel(name, art, schritte, dauer, stil)
        t = time.time()
        ist = rw.screen_text("B" + name.replace("_", "")[:20], v)
        dt_ = time.time() - t
        tr, ae, mu = bewerten(soll, ist)
        ges_t += tr; ges_s += len(soll); ges_m += mu; ges_z += dt_
        print(f"{name:16} {tr:>3}/{len(soll):<3} {ae:6.2f} {mu:5d} {dt_:5.1f}s")
        if "-v" in sys.argv:
            print("   ", ist.replace("\n", " | ")[:300])
    print(f"{'TOTAL':16} {ges_t:>3}/{ges_s:<3} {'':6} {ges_m:5d} {ges_z:5.1f}s")


main()
