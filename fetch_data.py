#!/usr/bin/env python3
"""Pull US Treasury curve + macro series from FRED (no API key needed) and
write data.js for the Regime Tracker dashboard.  Run daily:  python3 fetch_data.py
"""
import csv, io, json, sys, urllib.request, datetime as dt, os, re, time, html
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

START = "2000-01-01"
DAILY = {  # FRED id -> key
    "DGS3MO": "y3m", "DGS1": "y1", "DGS2": "y2", "DGS5": "y5", "DGS7": "y7",
    "DGS10": "y10", "DGS20": "y20", "DGS30": "y30",
    "DFF": "ff", "DGS1MO": "b1m", "DGS6MO": "b6m", "T10YIE": "be10", "DFII10": "r10", "BAMLH0A0HYM2": "hy",
}
MONTHLY = {"UNRATE": "unrate", "PCEPILFE": "corepce", "CPIAUCSL": "cpi", "NROU": "nairu"}

UA = {"User-Agent": "Mozilla/5.0 (fi-regime-tracker)"}

def get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def fred(sid):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={START}"
    for attempt in range(4):
        txt = get(url)
        if not txt.lstrip().startswith("<"): break
        time.sleep(2 + 3 * attempt)   # FRED occasionally serves a bot-check page; back off
    else:
        raise RuntimeError("FRED returned HTML")
    out = {}
    for row in csv.reader(io.StringIO(txt)):
        if len(row) < 2 or row[0][:1] not in "12": continue
        try: out[row[0]] = float(row[1])
        except ValueError: pass
    return out

MONTHS = {m: i for i, m in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"], 1)}

def fomc_calendar():
    """Decision dates (2nd day of each meeting) scraped from the Fed's FOMC calendar page."""
    s = get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm")
    out = []
    for m in re.finditer(r"(\d{4}) FOMC Meetings", s):
        y = int(m.group(1)); nxt = s.find("FOMC Meetings", m.end())
        seg = s[m.end(): nxt if nxt > 0 else len(s)]
        for mon, day in re.findall(r"fomc-meeting__month[^>]*>(?:<strong>)?([^<]+)<.*?fomc-meeting__date[^>]*>([^<]+)<", seg, re.S):
            mon = mon.split("/")[-1].strip(); nums = re.findall(r"\d+", day)
            if mon not in MONTHS or not nums: continue
            mo, d = MONTHS[mon], int(nums[-1])
            if "/" in day or (len(nums) == 2 and int(nums[1]) < int(nums[0])): mo = mo + 1 if mo < 12 else 12
            out.append({"d": f"{y}-{mo:02d}-{d:02d}", "sep": "*" in day})
    return sorted({o["d"]: o for o in out}.values(), key=lambda o: o["d"])

HAWK = ["inflation remains elevated", "upside risk", "restrictive", "tighten", "higher for longer", "raise the", "rate increase",
        "further increase", "vigilant", "persistent inflation", "price stability", "overheat", "not yet", "premature", "patient"]
DOVE = ["cut", "lower the", "easing", "ease policy", "accommodat", "downside risk", "labor market has softened", "weaken",
        "slowing", "rising unemployment", "recalibrat", "less restrictive", "support the labor market", "reduce the target"]

def tone(text):
    t = text.lower(); h = sum(t.count(w) for w in HAWK); d = sum(t.count(w) for w in DOVE)
    return {"h": h, "d": d, "s": round((h - d) / (h + d), 2) if h + d else 0}

FEEDS = [("Monetary policy", "press_monetary"), ("Speech", "speeches"), ("Testimony", "testimony"), ("Press", "press_all")]

def fed_news(max_items=70, max_pages=14):
    items, seen = [], set()
    for cat, feed in FEEDS:
        try:
            root = ET.fromstring(get(f"https://www.federalreserve.gov/feeds/{feed}.xml").lstrip("\ufeff").strip())
        except Exception as e:
            print(f"  feed {feed}: FAILED {e}", file=sys.stderr); continue
        for it in root.iter("item"):
            link = (it.findtext("link") or "").strip()
            if not link or link in seen: continue
            seen.add(link)
            try: d = parsedate_to_datetime(it.findtext("pubDate")).isoformat()
            except Exception: d = ""
            items.append({"t": html.unescape((it.findtext("title") or "").strip()), "l": link, "d": d, "c": cat,
                          "x": html.unescape(re.sub("<[^>]+>", " ", it.findtext("description") or "")).strip()[:280]})
    items.sort(key=lambda x: x["d"], reverse=True); items = items[:max_items]
    pages = 0
    for x in items:   # keyword tone on the full text of policy statements, speeches and testimony
        if x["c"] == "Press" or pages >= max_pages: continue
        try:
            time.sleep(0.5); body = get(x["l"], 30); pages += 1
            art = body[body.find('id="article"'):] if 'id="article"' in body else body
            text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", art))))[:60000]
            x["tone"] = tone(text)
        except Exception as e:
            print(f"  page {x['l']}: {e}", file=sys.stderr)
    return items

def main():
    series = {}
    for sid, key in {**DAILY, **MONTHLY}.items():
        time.sleep(0.6)
        try:
            series[key] = fred(sid); print(f"  {sid:14s} {len(series[key]):6d} obs", file=sys.stderr)
        except Exception as e:
            print(f"  {sid}: FAILED {e}", file=sys.stderr); series[key] = {}
    # business-day calendar = days where 10y prints
    dates = sorted(series["y10"].keys())
    last, age = {}, {}
    cols = {k: [] for k in DAILY.values()}
    for d in dates:
        for k in DAILY.values():
            v = series[k].get(d)
            if v is not None: last[k], age[k] = v, 0
            else: age[k] = age.get(k, 99) + 1
            # forward-fill holidays only (<=5 business days); real gaps (e.g. 30Y 2002-06) stay null
            cols[k].append(round(last[k], 3) if k in last and age[k] <= 5 else None)
    # monthly: YoY inflation for pce / cpi, level for unrate / nairu (quarterly)
    def yoy(s):
        ks = sorted(s); return {k: round((s[k] / s[ks[i-12]] - 1) * 100, 2) for i, k in enumerate(ks) if i >= 12}
    monthly = {
        "unrate": series["unrate"], "corepce": yoy(series["corepce"]), "cpi": yoy(series["cpi"]),
        "nairu": series["nairu"],
    }
    mdates = sorted(series["unrate"].keys())
    mcols = {"dates": mdates}
    for k, s in monthly.items():
        ks, lastv, arr = sorted(s), None, []
        j = 0
        for d in mdates:
            while j < len(ks) and ks[j] <= d: lastv = s[ks[j]]; j += 1
            arr.append(lastv)
        mcols[k] = arr
    try: fomc = fomc_calendar(); print(f"  FOMC calendar  {len(fomc)} meetings", file=sys.stderr)
    except Exception as e: fomc = []; print(f"  FOMC calendar FAILED {e}", file=sys.stderr)
    try: news = fed_news(); print(f"  Fed news       {len(news)} items", file=sys.stderr)
    except Exception as e: news = []; print(f"  Fed news FAILED {e}", file=sys.stderr)
    payload = {"generated": dt.datetime.now().isoformat(timespec="minutes"),
               "dates": dates, **cols, "monthly": mcols, "fomc": fomc, "news": news}
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.js")
    with open(out, "w") as f:
        f.write("window.FI_DATA=" + json.dumps(payload, separators=(",", ":")) + ";")
    print(f"wrote {out}  ({len(dates)} days, last {dates[-1]})", file=sys.stderr)

if __name__ == "__main__":
    main()
