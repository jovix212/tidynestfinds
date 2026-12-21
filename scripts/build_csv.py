"""Build a Pinterest bulk-upload CSV from data/batch3.json (only pins whose image exists).
Usage: python3 scripts/build_csv.py START_UTC OUT.csv [per_day]
START_UTC like 2026-12-22T12:00. Slots spread across 12:00-04:00 UTC (US evening)."""
import csv, json, os, sys, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
start = dt.datetime.fromisoformat(sys.argv[1]); out = sys.argv[2]; per_day = int(sys.argv[3]) if len(sys.argv) > 3 else 8
SLOTS = ["12:00", "13:30", "15:00", "17:00", "19:00", "23:00", "01:00", "02:30", "04:00"][:per_day]
spec = json.load(open(os.path.join(ROOT, "data", "batch3.json")))
ready = [p for p in spec["pins"] if p.get("status") != "scheduled" and os.path.exists(os.path.join(ROOT, "pins", "canva2", p["img"]))]
# interleave topics so the same board never posts twice in a row
by = {}
for p in ready: by.setdefault(p["slug"], []).append(p)
order = []
while any(by.values()):
    for k in list(by):
        if by[k]: order.append(by[k].pop(0))
times = []; day = start.date()
while len(times) < len(order):
    for s in SLOTS:
        h, m = map(int, s.split(":")); t = dt.datetime.combine(day, dt.time(h, m))
        if h < 12: t += dt.timedelta(days=1)   # 23:00-04:00 belongs to the same US evening
        if t >= start and len(times) < len(order): times.append(t)
    day += dt.timedelta(days=1)
times.sort()
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"])
    for p, t in zip(order, times):
        kw = p["board"].lower().replace(" ideas", "") + ", small space organization, renter friendly"
        w.writerow([p["title"], p["image_url"], p["board"], "", p["desc"], p["link"], t.strftime("%Y-%m-%dT%H:%M:%S"), kw])
        p["status"] = "scheduled"; p["publish_utc"] = t.isoformat(); p["csv"] = os.path.basename(out)
json.dump(spec, open(os.path.join(ROOT, "data", "batch3.json"), "w"), indent=1)
print(f"{len(order)} pins written to {out}; first {times[0] if times else '-'}, last {times[-1] if times else '-'}")
