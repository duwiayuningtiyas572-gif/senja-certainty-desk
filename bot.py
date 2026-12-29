"""Senja Certainty Desk — diversified favorite-carry on predicted.gg.

MPPM(gamma=10) punishes variance quadratically, so this bot does not chase
lottery tickets. It buys the near-certain side (0.90-0.985) of liquid
Polymarket contracts, diversified across themes, sized so total exposure
stays under half of paper equity, and harvests convergence toward $1:
sell at >=0.995, cut at <0.80, recycle proceeds into fresh favorites.
Every race order is tagged mf1.<commit8>.<n>.
"""
import hashlib, json, os, re, time, urllib.request
from datetime import datetime, timezone

API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
KEY = os.environ["CT_API_KEY"]
COMMIT8 = os.environ["RACE_COMMIT8"].lower()
STATE = os.environ.get("BOT_STATE", "/tmp/senja-predictions-state.json")
DEADLINE = datetime(2027, 1, 2, 23, 47, tzinfo=timezone.utc).timestamp()
PER_NAME = 1800.0
MAX_NAMES = 24
MAX_EXPOSURE_FRAC = 0.45
seq = int(time.time())

def call(path, payload=None, base=API, auth=True):
    req = urllib.request.Request(base + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json", "User-Agent": "senja-certainty",
                 **({"Authorization": f"Bearer {KEY}"} if auth else {})},
        method="POST" if payload is not None else "GET")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception:
            if attempt == 3: raise
            time.sleep(3 * (attempt + 1))

def symbol(slug, side, token):
    suffix = f"_{side}.POLYMARKET"
    name = re.sub(r"^_|_$", "", re.sub(r"[^A-Z0-9]+", "_", slug.upper()))
    room = 64 - len(suffix)
    if len(name) > room:
        h = hashlib.sha256(f"{name}:{token}".encode()).hexdigest()[:8].upper()
        name = name[:room - 9].rstrip("_") + "_" + h
    return name + suffix

def candidates():
    out, now = [], time.time()
    for off in range(0, 400, 100):
        ms = call(f"/markets?active=true&closed=false&order=volume24hr&ascending=false&limit=100&offset={off}",
                  base="https://gamma-api.polymarket.com", auth=False)
        for m in ms:
            try:
                prices = json.loads(m["outcomePrices"]) if isinstance(m["outcomePrices"], str) else m["outcomePrices"]
                tokens = json.loads(m["clobTokenIds"]) if isinstance(m["clobTokenIds"], str) else m["clobTokenIds"]
                ends = datetime.fromisoformat(m["endDate"].replace("Z", "+00:00")).timestamp()
                vol = float(m.get("volume24hr") or 0)
            except Exception:
                continue
            if vol < 20000 or not (now + 12 * 3600 < ends < now + 21 * 86400):
                continue
            for i, side in enumerate(("YES", "NO")):
                p = float(prices[i])
                if 0.90 <= p <= 0.985:
                    days = max((ends - now) / 86400, 0.25)
                    carry = ((1 - p) / p) / days  # convergence yield per day
                    theme = re.sub(r"[^a-z ]", "", m["question"].lower()).split()
                    out.append({"symbol": symbol(m["slug"], side, tokens[i]), "price": p,
                                "carry": carry, "ends": ends, "q": m["question"],
                                "theme": " ".join(theme[:3])})
    out.sort(key=lambda c: -c["carry"])
    return out

def order(side, sym, notional=None, qty=None):
    global seq
    seq += 1
    body = {"client_order_id": f"mf1.{COMMIT8}.{seq}", "symbol": sym,
            "asset_class": "prediction", "side": side, "type": "market",
            "time_in_force": "gtc"}
    if notional: body["notional"] = f"{notional:.2f}"
    if qty: body["qty"] = qty
    try:
        r = call("/v1/orders", body)
        print(f"{side} {sym} {notional or qty} -> {r.get('order', {}).get('status')}", flush=True)
        return True
    except Exception as e:
        print(f"order refused {sym}: {e}", flush=True)
        return False

def cycle():
    acct = call("/v1/account"); equity = float(acct.get("equity") or 100000)
    pos = {p["symbol"]: p for p in call("/v1/positions").get("items", []) if float(p.get("qty") or 0) > 0}
    cands = candidates()
    price = {c["symbol"]: c["price"] for c in cands}
    # Harvest / cut held names we can still price.
    for sym, p in list(pos.items()):
        px = price.get(sym)
        if px is not None and (px >= 0.995 or px < 0.80):
            if order("sell", sym, qty=str(p["qty"])):
                pos.pop(sym, None)
    exposure = sum(float(p.get("qty") or 0) * price.get(s, 0.95) for s, p in pos.items())
    themes = set()
    for c in cands:
        if len(pos) >= MAX_NAMES or exposure >= equity * MAX_EXPOSURE_FRAC:
            break
        if c["symbol"] in pos or c["theme"] in themes:
            continue
        themes.add(c["theme"])
        if order("buy", c["symbol"], notional=PER_NAME):
            pos[c["symbol"]] = {"qty": PER_NAME / c["price"]}
            exposure += PER_NAME
    print(f"equity={equity:.2f} positions={len(pos)} exposure~{exposure:.0f}", flush=True)

if __name__ == "__main__":
    while time.time() < DEADLINE:
        try: cycle()
        except Exception as e: print("cycle error", e, flush=True)
        time.sleep(900)
