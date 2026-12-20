#!/usr/bin/env python3
"""Tidy Nest Finds - Pinterest content engine.

Reads data/guides.json + config.json, then writes:
  site/            static website (guide pages with affiliate links, privacy page, pin images)
  out/pins_*.csv   Pinterest bulk-upload files (max 200 pins each), already scheduled
Run:  python3 build.py
"""
import csv, datetime as dt, html, json, os, random, textwrap, urllib.parse
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(ROOT, "config.json")))
DATA = json.load(open(os.path.join(ROOT, "data", "guides.json")))
SITE, OUT = ROOT, os.path.join(ROOT, "out")
PIN_SUB = CFG.get("pin_subdir", "").strip("/")
PIN_DIR = os.path.join(SITE, "pins", PIN_SUB) if PIN_SUB else os.path.join(SITE, "pins")
PIN_URL = f"{CFG['site_base_url'].rstrip('/')}/pins/" + (PIN_SUB + "/" if PIN_SUB else "")
for d in (SITE, OUT, PIN_DIR, os.path.join(SITE, "guides")):
    os.makedirs(d, exist_ok=True)

BRAND = DATA["brand"]
BASE = CFG["site_base_url"].rstrip("/")
TAG = CFG["amazon_tracking_id"]
DISCLOSURE = "As an Amazon Associate I earn from qualifying purchases."

def amazon_link(p):
    if p.get("asin"):  # specific product, full URL with our tag
        return f"https://www.amazon.com/dp/{p['asin']}?tag={TAG}"
    return "https://www.amazon.com/s?" + urllib.parse.urlencode({"k": p["query"], "tag": TAG})

# ---------- pin images ----------
F = "/usr/share/fonts/opentype/inter/"
def font(w, s): return ImageFont.truetype(F + {"b": "Inter-Bold.otf", "x": "InterDisplay-Bold.otf", "m": "InterDisplay-Medium.otf", "r": "Inter-Regular.otf"}[w], s)

PALETTES = [  # bg, card, accent, text, muted
    ("#F3EDE4", "#FFFFFF", "#C8693B", "#2B2622", "#7A6F66"),
    ("#E6EEE9", "#FFFFFF", "#3F7A5E", "#1F2A24", "#5F6E66"),
    ("#EDE9F3", "#FFFFFF", "#6A4FA3", "#231F2B", "#6C6577"),
    ("#E8EEF4", "#FFFFFF", "#2F6690", "#1C2833", "#5E6B78"),
    ("#F6E9E9", "#FFFFFF", "#B04A5A", "#2E2023", "#7B6266"),
]

def wrap(draw, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= width: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def fit_headline(draw, text, width, max_lines=4):
    for size in range(104, 50, -4):
        f = font("x", size); ls = wrap(draw, text, f, width)
        if len(ls) <= max_lines: return f, ls, size
    return f, ls, size

def make_pin(path, headline, items, kicker, pal):
    if os.path.exists(path) and CFG.get("keep_existing_images", True):
        return  # image supplied externally (e.g. Canva) or already built
    bg, card, acc, tx, mu = pal
    W, H = 1000, 1500
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    d.rounded_rectangle((60, 60, W - 60, H - 60), 36, fill=card)
    x, y, inner = 120, 130, W - 240
    d.text((x, y), kicker.upper(), font=font("b", 30), fill=acc); y += 70
    f, ls, size = fit_headline(d, headline, inner)
    for l in ls: d.text((x, y), l, font=f, fill=tx); y += int(size * 1.12)
    y += 30; d.rectangle((x, y, x + 120, y + 8), fill=acc); y += 60
    fi = font("m", 40)
    for i, it in enumerate(items[:5], 1):
        d.ellipse((x, y, x + 56, y + 56), fill=acc)
        n = str(i); d.text((x + 28 - d.textlength(n, font=font("b", 30)) / 2, y + 10), n, font=font("b", 30), fill=card)
        for j, l in enumerate(wrap(d, it, fi, inner - 90)[:2]):
            d.text((x + 86, y + 4 + j * 50), l, font=fi, fill=tx)
        y += 110 if len(wrap(d, it, fi, inner - 90)) > 1 else 84
        if y > H - 330: break
    d.rounded_rectangle((x, H - 280, W - 120, H - 180), 50, fill=acc)
    cta = "See the full list"; fc = font("b", 40)
    d.text(((W - d.textlength(cta, font=fc)) / 2, H - 255), cta, font=fc, fill=card)
    d.text(((W - d.textlength(BRAND, font=font("m", 30))) / 2, H - 140), BRAND, font=font("m", 30), fill=mu)
    im.save(path, "PNG", optimize=True)

# ---------- website ----------
CSS = """body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;max-width:720px;margin:0 auto;padding:24px;color:#2b2622;background:#faf7f2;line-height:1.6}
a{color:#c8693b}.disc{font-size:14px;background:#fff3e8;padding:10px 14px;border-radius:8px}.p{background:#fff;border-radius:14px;padding:18px 20px;margin:18px 0;box-shadow:0 1px 3px #0001}
.btn{display:inline-block;background:#c8693b;color:#fff;padding:10px 18px;border-radius:999px;text-decoration:none;font-weight:600}h1{line-height:1.2}footer{font-size:13px;color:#7a6f66;margin-top:40px}
.p:target{outline:3px solid #c8693b}.qp{background:#fff;border:2px solid #c8693b;border-radius:14px;padding:14px 18px;margin:18px 0}.qp h2{margin:0 0 8px;font-size:20px}.qp ol{margin:0;padding-left:20px}.qp li{margin:6px 0}.qp a{font-weight:700}.hero{width:100%;max-width:320px;border-radius:14px;display:block;margin:12px auto}.btn{font-size:17px;padding:12px 22px}"""

def page(title, body, desc="", url="", image=""):
    og = (f'<meta property="og:type" content="article"><meta property="og:site_name" content="{BRAND}">'
          f'<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">'
          + (f'<meta property="og:url" content="{url}"><link rel="canonical" href="{url}">' if url else "")
          + (f'<meta property="og:image" content="{image}">' if image else ""))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | {BRAND}</title><meta name="description" content="{html.escape(desc)}">{og}{CFG.get('pinterest_verify_meta','')}
<style>{CSS}</style></head><body><p><a href="{BASE}/">{BRAND}</a></p>{body}
<footer>{DISCLOSURE} Prices change; check Amazon for the current price. <a href="{BASE}/privacy.html">Privacy</a></footer></body></html>"""

def quick_picks(g, heading="Quick picks"):
    items = "".join(f"<li>{html.escape(p.get('pick') or p['name'])} ({p['price']}): <a rel='sponsored nofollow' href='{html.escape(amazon_link(p))}'>See it on Amazon &rarr;</a></li>" for p in g["products"])
    return f"<div class='qp'><h2>{heading}</h2><ol>{items}</ol></div>"

def build_site():
    idx = []
    for g in DATA["guides"]:
        parts = [f"<h1>{html.escape(g['title'])}</h1><p class='disc'>This page contains affiliate links. {DISCLOSURE}</p><p>{html.escape(g['intro'])}</p>", quick_picks(g, "Quick picks (tap to see today's price)"), f"<img class='hero' src='{PIN_URL}{g['slug']}-h1.png' alt='{html.escape(g['title'])}' loading='lazy'>"]
        for i, p in enumerate(g["products"], 1):
            parts.append(f"<div class='p' id='item{i}'><h2>{i}. {html.escape(p['name'])}</h2><p>{html.escape(p['why'])}</p>"
                         + (f"<p><strong>Our pick:</strong> {html.escape(p['pick'])}</p>" if p.get('pick') else "") + f"<p>Typical price: {p['price']}</p><a class='btn' rel='sponsored nofollow' href='{html.escape(amazon_link(p))}'>See it on Amazon &rarr;</a></div>")
        open(os.path.join(SITE, "guides", g["slug"] + ".html"), "w").write(page(g["title"], "".join(parts), g["intro"],
            url=f"{BASE}/guides/{g['slug']}.html", image=f"{PIN_URL}{g['slug']}-h1.png"))
        idx.append(f"<li><a href='{BASE}/guides/{g['slug']}.html'>{html.escape(g['title'])}</a></li>")
    arts = build_articles()
    aidx = "".join(f"<li><a href='{BASE}/articles/{a['slug']}.html'>{html.escape(a['title'])}</a></li>" for a in arts)
    open(os.path.join(SITE, "index.html"), "w").write(page("Small-space organizing ideas", f"<h1>{BRAND}</h1><p>Small-space organizing ideas and budget home finds.</p><h2>Shopping guides</h2><ul>{''.join(idx)}</ul><h2>How-to articles</h2><ul>{aidx}</ul>", "Small-space organizing ideas and budget home finds.", url=f"{BASE}/"))
    open(os.path.join(SITE, "privacy.html"), "w").write(page("Privacy policy", f"<h1>Privacy policy</h1><p>Last updated: 20 December 2026.</p><h2>This website</h2><p>{BRAND} does not collect personal information from visitors. Links to Amazon are affiliate links; Amazon may set cookies when you click them, under Amazon's own privacy policy. This site does not use its own tracking cookies or analytics.</p><h2>Tidy Nest Scheduler (our Pinterest app)</h2><p>Tidy Nest Scheduler is a private tool that publishes {BRAND}'s own pins to {BRAND}'s own Pinterest account. It is used only by the owner of this site and is not offered to other Pinterest users.</p><ul><li><strong>What it accesses:</strong> through Pinterest's official OAuth sign-in it requests the scopes boards:read, boards:write, pins:read, pins:write and user_accounts:read, only to list our boards, create boards and pins, and confirm which account is connected.</li><li><strong>What it stores:</strong> only the OAuth refresh token for our own account, encrypted (AES-256) in our private automation. It never sees or stores Pinterest passwords, and it stores no data about other Pinterest users.</li><li><strong>What it shares:</strong> nothing. No Pinterest data is sold, shared or used for advertising.</li><li><strong>Retention and deletion:</strong> the token is kept only while the connection is active. Access can be removed at any time in Pinterest settings (Security and logins, Apps), after which the stored token stops working and is deleted.</li></ul><h2>Contact</h2><p>Questions about this policy: open an issue at <a href='https://github.com/jovix212/tidynestfinds/issues'>github.com/jovix212/tidynestfinds/issues</a> or message <a href='https://www.pinterest.com/tidynestfinds_/'>Tidy Nest Finds on Pinterest</a>.</p>"))
    open(os.path.join(SITE, ".nojekyll"), "w").write("")
    urls = [f"{BASE}/"] + [f"{BASE}/guides/{g['slug']}.html" for g in DATA["guides"]] + [f"{BASE}/articles/{a['slug']}.html" for a in arts]
    today = dt.date.today().isoformat()
    open(os.path.join(SITE, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in urls) + "</urlset>\n")
    open(os.path.join(SITE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")


# ---------- search articles (second traffic track) ----------
def build_articles():
    path = os.path.join(ROOT, "data", "articles.json")
    if not os.path.exists(path): return []
    arts = json.load(open(path))["articles"]; gmap = {g["slug"]: g for g in DATA["guides"]}
    os.makedirs(os.path.join(SITE, "articles"), exist_ok=True)
    for a in arts:
        g = gmap[a["guide"]]; body = [f"<h1>{html.escape(a['title'])}</h1><p class='disc'>This article contains affiliate links. {DISCLOSURE}</p><p>{html.escape(a['intro'])}</p>", quick_picks(g, "In a hurry? Our top picks")]
        for sec in a["sections"]:
            body.append(f"<h2>{html.escape(sec[0])}</h2><p>{html.escape(sec[1])}</p>")
            for i in (sec[2] if len(sec) > 2 else []):
                p = g["products"][i]
                body.append(f"<div class='p'><strong>{html.escape(p.get('pick') or p['name'])}</strong>: {html.escape(p['why'])} "
                            f"<a class='btn' rel='sponsored nofollow' href='{html.escape(amazon_link(p))}'>See it on Amazon &rarr;</a></div>")
        body.append(f"<p>See all our picks in <a href='{BASE}/guides/{g['slug']}.html'>{html.escape(g['title'])}</a>.</p>")
        if a.get("faq"):
            body.append("<h2>FAQ</h2>" + "".join(f"<h3>{html.escape(q)}</h3><p>{html.escape(ans)}</p>" for q, ans in a["faq"]))
            ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in a["faq"]]}
            body.append(f"<script type='application/ld+json'>{json.dumps(ld)}</script>")
        url = f"{BASE}/articles/{a['slug']}.html"
        open(os.path.join(SITE, "articles", a["slug"] + ".html"), "w").write(page(a["title"], "".join(body), a["description"], url=url, image=f"{PIN_URL}{g['slug']}-h1.png"))
    return arts

# ---------- pins + schedule ----------
def build_pins():
    rnd = random.Random(7); pins = []
    for gi, g in enumerate(DATA["guides"]):
        url = f"{BASE}/guides/{g['slug']}.html"; names = [p["name"] for p in g["products"]]
        for hi, hook in enumerate(g["hooks"]):
            fn = f"{g['slug']}-h{hi+1}.png"; pal = PALETTES[(gi + hi) % len(PALETTES)]
            items = names[hi % 5:] + names[:hi % 5]
            make_pin(os.path.join(PIN_DIR, fn), hook, items, "Small space ideas", pal)
            desc = f"{g['intro']} Ideas include {', '.join(n.lower() for n in names[:3])} and more. (Affiliate links)"
            pins.append(dict(group=gi, title=hook[:100], img=fn, board=g["board"], desc=desc[:500], link=url, kw=g["keywords"]))
        for pi, p in enumerate(g["products"]):
            fn = f"{g['slug']}-p{pi+1}.png"; pal = PALETTES[(gi + pi + 2) % len(PALETTES)]
            low = p['price'].split('-')[0]; kw0 = g['keywords'].split(',')[0].strip().title(); head = f"{kw0}: {p['name'].split('(')[0].strip().title()} for About {low}"
            make_pin(os.path.join(PIN_DIR, fn), head, [p["why"]] + [n for n in names if n != p["name"]][:2], "Budget find", pal)
            desc = f"{p['why']} One of our favourite {g['board'].lower()} finds, around {p['price']}. (Affiliate link)"
            pins.append(dict(group=gi, title=head[:100], img=fn, board=g["board"], desc=desc[:500], link=f"{url}#item{pi+1}", kw=g["keywords"]))
    # interleave so the same guide never posts twice in a row
    by = {}
    for p in pins: by.setdefault(p["group"], []).append(p)
    for v in by.values(): rnd.shuffle(v)
    order = []
    while any(by.values()):
        for k in sorted(by):
            if by[k]: order.append(by[k].pop())
    return order

def schedule(pins):
    start = dt.date.fromisoformat(CFG["start_date"]); slots_utc = CFG["post_times_utc"]
    out, day, i = [], 0, 0
    nb = CFG.get("not_before_utc", "")  # e.g. "2026-12-14T06:00:00"
    while i < len(pins):
        n = next(r["pins_per_day"] for r in CFG["ramp"] if day < r["until_day"])
        for s in sorted(slots_utc[:n]):
            if i >= len(pins): break
            when = f"{start + dt.timedelta(days=day)}T{s}:00"
            if nb and when < nb: continue  # slot already past / too soon
            pins[i]["date"] = when; out.append(pins[i]); i += 1
        day += 1
    return out

def write_csv(pins):
    for b in range(0, len(pins), 200):
        with open(os.path.join(OUT, f"pins_{b//200+1}.csv"), "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"])
            for p in pins[b:b+200]:
                w.writerow([p["title"], PIN_URL + p["img"], p["board"], "", p["desc"], p["link"], p["date"], p["kw"]])

if __name__ == "__main__":
    build_site(); pins = schedule(build_pins()); write_csv(pins)
    print(f"{len(pins)} pins, first {pins[0]['date']}, last {pins[-1]['date']}")
