import json, os, sys, time, csv
import requests

G = "https://gamma-api.polymarket.com/markets"
C = "https://clob.polymarket.com/prices-history"
MINVOL = 10000
HZ = [30, 7, 1]
CACHE = "pm_cache"
os.makedirs(CACHE, exist_ok=True)

def get(url, p, tries=6):
    for i in range(tries):
        try:
            r = requests.get(url, params=p, timeout=30)
        except Exception:
            time.sleep(2 ** i)
            continue
        if r.status_code == 429:
            time.sleep(float(r.headers.get("retry-after", 2 ** i)))
            continue
        if r.status_code >= 500:
            time.sleep(2 ** i)
            continue
        if r.ok:
            return r.json()
        return None
    return None

def markets():
    f = f"{CACHE}/markets.json"
    if os.path.exists(f):
        return json.load(open(f))
    out, off, lim = [], 0, 100
    while True:
        j = get(G, {"closed": "true", "limit": lim, "offset": off,
                    "order": "volumeNum", "ascending": "false"})
        if not j:
            break
        out += j
        if len(out) % 1000 < lim:
            print(f"markets {len(out)}", flush=True)
        if len(j) < lim:
            break
        v = j[-1].get("volumeNum") or j[-1].get("volume") or 0
        if float(v) < MINVOL:
            break
        off += lim
        time.sleep(0.25)
    json.dump(out, open(f, "w"))
    return out

def clean(ms):
    out = []
    for m in ms:
        try:
            v = float(m.get("volumeNum") or m.get("volume") or 0)
            if v < MINVOL:
                continue
            op = m.get("outcomePrices")
            op = json.loads(op) if isinstance(op, str) else op
            if not op or len(op) != 2:
                continue
            a, b = float(op[0]), float(op[1])
            if not ((a > 0.99 and b < 0.01) or (a < 0.01 and b > 0.99)):
                continue
            tk = m.get("clobTokenIds")
            tk = json.loads(tk) if isinstance(tk, str) else tk
            if not tk:
                continue
            ct = m.get("closedTime") or m.get("endDate")
            if not ct:
                continue
            out.append({"id": str(m["id"]), "q": m.get("question", ""),
                        "tok": tk[0], "y": 1 if a > 0.5 else 0,
                        "vol": v, "ct": ct})
        except Exception:
            continue
    return out

def ts(s):
    import re, calendar
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})", s)
    if not m:
        return None
    return calendar.timegm([int(x) for x in m.groups()] + [0, 0, 0])

def hist(tok):
    f = f"{CACHE}/h_{tok[:24]}.json"
    if os.path.exists(f):
        return json.load(open(f))
    j = get(C, {"market": tok, "interval": "max", "fidelity": 720})
    h = (j or {}).get("history") or []
    json.dump(h, open(f, "w"))
    time.sleep(0.25)
    return h

def px(h, t):
    b = [x for x in h if x["t"] <= t]
    if not b:
        return None
    if t - b[-1]["t"] > 86400:
        return None
    return float(b[-1]["p"])

def main():
    ms = clean(markets())
    print(f"kept {len(ms)}", flush=True)
    w = csv.writer(open("pm.csv", "w", newline=""))
    w.writerow(["id", "hz", "p", "y", "vol", "extreme", "n", "q"])
    for i, m in enumerate(ms):
        h = hist(m["tok"])
        if len(h) < 4:
            continue
        p0 = ts(m["ct"])
        if not p0:
            continue
        ps = [float(x["p"]) for x in h]
        ext = int(min(ps) > 0.95 or max(ps) < 0.05)
        for d in HZ:
            p = px(h, p0 - d * 86400)
            if p is None:
                continue
            w.writerow([m["id"], d, round(p, 4), m["y"], int(m["vol"]),
                        ext, len(h), m["q"][:90]])
        if i % 100 == 0:
            print(f"{i}/{len(ms)}", flush=True)

main()
