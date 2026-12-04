#!/usr/bin/env python3
"""
CopyGuard engine v1 (Day 2).
Core idea, shared across venues: given anchor (leader) events and the trades
around them, bucket same-direction followers at +0..1s/+1..3s/+3..10s/+10..30s,
measure the direction-aware median price penalty, produce a Crowding Score,
and flag wallets that appear FAST (+0..3s) in >=3 distinct events as
suspected dedicated copy bots. Read-only; never trades.

Adapters:
- Phoenix Perps (live): fills from perp-api.phoenix.trade; trader wallet =
  fee-payer of the fill tx, resolved via Solana RPC with a disk cache.
- Spot validation: pr6spr census summaries (27 Nov 2026) feed the same
  scoring/flagging code to prove it reproduces the published report.
"""
import json, os, sys, time, statistics, urllib.request
from datetime import datetime, timezone
from collections import Counter, defaultdict

PHOENIX = "https://perp-api.phoenix.trade"
RPC = os.environ.get("SOLANA_RPC", "https://api.mainnet-beta.solana.com")
CACHE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "wallet_cache.json")
BUCKETS = [("+0..1s", 0, 1), ("+1..3s", 1, 3), ("+3..10s", 3, 10), ("+10..30s", 10, 30)]

def score_from_buckets(b):
    # Crowd size = DISTINCT wallets, not fills: one wallet firing 17 fills
    # in 3s is a single actor, not a crowd (the spot census counted wallets).
    fast = len(set(b["+0..1s"].get("wallets", [])) |
               set(b["+1..3s"].get("wallets", [])))
    pen = b["+1..3s"]["median_penalty_pct"] or 0
    score = min(100.0, fast * 12 + max(0.0, pen) * 8)
    verdict = ("CROWDED - manual copy is late by construction" if score >= 60 else
               "MODERATE - followers exist, check the penalty" if score >= 30 else
               "CLEAN - no fast follower swarm detected")
    return round(score, 1), verdict

def bucketize(anchor, trades):
    """trades: dicts with ts, side, price, notional, wallet(optional), id"""
    out = {}
    for name, lo, hi in BUCKETS:
        fol = [t for t in trades if t["id"] != anchor["id"] and t["side"] == anchor["side"]
               and lo <= t["ts"] - anchor["ts"] <= hi]
        pens = []
        for t in fol:
            p = (t["price"] / anchor["price"] - 1) * 100
            pens.append(p if anchor["side"] in ("long", "buy") else -p)
        out[name] = {"followers": len(fol),
                     "wallets": sorted({t["wallet"] for t in fol if t.get("wallet")}),
                     "notional": round(sum(t["notional"] for t in fol), 2),
                     "median_penalty_pct": round(statistics.median(pens), 3) if pens else None}
    s, v = score_from_buckets(out)
    return {"buckets": out, "crowding_score": s, "verdict": v}

def flag_copy_bots(events_fast_wallets, min_events=3):
    """events_fast_wallets: list of sets of wallets fast (+0..3s) per event."""
    c = Counter()
    for ws in events_fast_wallets:
        for w in set(ws):
            c[w] += 1
    return [{"wallet": w, "fast_events": n} for w, n in c.most_common() if n >= min_events]

# ---------- Phoenix adapter ----------
def fetch_fills(symbol):
    req = urllib.request.Request(f"{PHOENIX}/v1/trades/{symbol}/fills",
                                 headers={"User-Agent": "copyguard/0.2"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    fills = []
    for f in data.get("data", []):
        try:
            ts = datetime.fromisoformat(f["timestamp"].replace("Z", "+00:00")).timestamp()
            qty, price = float(f["baseQty"]), float(f["price"])
        except Exception:
            continue
        fills.append({"id": f.get("transactionSignature", ""), "ts": ts, "qty": qty,
                      "price": price, "side": "long" if qty > 0 else "short",
                      "notional": abs(qty) * price, "wallet": None})
    fills.sort(key=lambda x: x["ts"])
    return fills

def _cache():
    try:
        return json.load(open(CACHE_PATH))
    except Exception:
        return {}

def resolve_wallet(sig, cache):
    if sig in cache:
        return cache[sig]
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getTransaction",
                       "params": [sig, {"encoding": "jsonParsed",
                                        "maxSupportedTransactionVersion": 0}]}).encode()
    req = urllib.request.Request(RPC, data=body, headers={"Content-Type": "application/json"})
    wallet = None
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        keys = (d.get("result") or {}).get("transaction", {}).get("message", {}).get("accountKeys", [])
        if keys:
            k = keys[0]
            wallet = k.get("pubkey") if isinstance(k, dict) else k
    except Exception:
        wallet = None
    cache[sig] = wallet
    return wallet

def phoenix_scan(symbols=("SOL", "BTC", "ETH"), top_n=5, min_gap_s=120, resolve_limit=40):
    cache = _cache()
    report = {"generated": datetime.now(timezone.utc).isoformat(), "symbols": {}}
    all_fast = []
    resolved = 0
    for sym in symbols:
        fills = fetch_fills(sym)
        anchors, last = [], None
        for f in sorted(fills, key=lambda x: -x["notional"]):
            if all(abs(f["ts"] - a["ts"]) >= min_gap_s for a in anchors):
                anchors.append(f)
            if len(anchors) >= top_n:
                break
        events = []
        for a in anchors:
            res = bucketize(a, fills)
            res["anchor"] = {"time": datetime.fromtimestamp(a["ts"], timezone.utc).isoformat(),
                             "side": a["side"], "price": a["price"],
                             "notional": round(a["notional"], 2), "sig": a["id"]}
            events.append(res)
            fast_fills = [t for t in fills if t["id"] != a["id"] and t["side"] == a["side"]
                          and 0 <= t["ts"] - a["ts"] <= 3]
            ws = set()
            for t in fast_fills:
                if resolved >= resolve_limit:
                    break
                w = resolve_wallet(t["id"], cache)
                resolved += 1
                if w:
                    ws.add(w)
                time.sleep(0.35)
            all_fast.append(ws)
            res["fast_wallets_resolved"] = sorted(ws)
        report["symbols"][sym] = {"fills": len(fills), "events": events}
    json.dump(cache, open(CACHE_PATH, "w"), indent=1)
    report["suspected_copy_bots"] = flag_copy_bots(all_fast)
    report["wallets_resolved_this_run"] = resolved
    return report

if __name__ == "__main__":
    rep = phoenix_scan()
    out = os.path.join(os.path.dirname(__file__), "..", "data", "day2_scan.json")
    json.dump(rep, open(out, "w"), indent=2)
    for sym, s in rep["symbols"].items():
        print(f"== {sym}: {s['fills']} fills, {len(s['events'])} anchor events")
        for e in s["events"]:
            b = e["buckets"]
            print(f"  {e['anchor']['time']} {e['anchor']['side']:5s} ${e['anchor']['notional']:>10,.0f} "
                  f"score={e['crowding_score']:>5} fast=+0..3s:{b['+0..1s']['followers']+b['+1..3s']['followers']} "
                  f"-> {e['verdict']}")
    print("suspected copy bots (>=3 fast events):", rep["suspected_copy_bots"])
    print("wallets resolved:", rep["wallets_resolved_this_run"])
