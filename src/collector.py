#!/usr/bin/env python3
"""
CopyGuard collector (Day 3): polls Phoenix fills for SOL/BTC/ETH, accumulates
them in data/fills_store.json (dedup by sig+ts+qty), resolves trader wallets
(fee-payer via Solana RPC, cached) for a bounded batch per run, and rebuilds
data/wallet_stats.json — per-wallet activity + crowding of each top wallet's
largest fill. Designed to be run repeatedly (cron every 10 min) — idempotent.
Read-only; never trades.
"""
import json, os, sys, time
from collections import defaultdict
sys.path.insert(0, os.path.dirname(__file__))
from engine import fetch_fills, bucketize, _cache, CACHE_PATH
from resolve import resolve_many, save_cache

BASE = os.path.join(os.path.dirname(__file__), "..")
STORE = os.path.join(BASE, "data", "fills_store.json")
STATS = os.path.join(BASE, "data", "wallet_stats.json")
SYMBOLS = ("SOL", "BTC", "ETH")
RESOLVE_BATCH = int(os.environ.get("CG_RESOLVE_BATCH", "25"))

def key(f, sym):
    return f"{sym}|{f['id']}|{f['ts']}|{f['qty']}"

def main():
    try:
        store = json.load(open(STORE))
    except Exception:
        store = {}
    cache = _cache()
    new = 0
    for sym in SYMBOLS:
        for f in fetch_fills(sym):
            k = key(f, sym)
            if k not in store:
                f["symbol"] = sym
                store[k] = f
                new += 1
            elif store[k].get("wallet") is None and cache.get(f["id"]):
                store[k]["wallet"] = cache[f["id"]]
    # resolve a bounded batch, newest first
    pending = sorted((f for f in store.values() if not f.get("wallet")),
                     key=lambda x: -x["notional"])
    resolved = resolve_many(pending, cache, limit=RESOLVE_BATCH)
    for f in store.values():
        if not f.get("wallet") and cache.get(f["id"]):
            f["wallet"] = cache[f["id"]]
    save_cache(cache)
    json.dump(store, open(STORE, "w"))
    # wallet stats
    by_wallet = defaultdict(list)
    for f in store.values():
        if f.get("wallet"):
            by_wallet[f["wallet"]].append(f)
    fills_by_sym = defaultdict(list)
    for f in store.values():
        fills_by_sym[f["symbol"]].append(f)
    stats = []
    for w, fs in by_wallet.items():
        fs.sort(key=lambda x: x["ts"])
        # Wallet score = its MOST crowded event among its top fills,
        # not just the single biggest fill - crowding is a worst-case property.
        crowd, biggest = None, None
        for cand in sorted(fs, key=lambda x: -x["notional"])[:8]:
            c = bucketize(cand, fills_by_sym[cand["symbol"]])
            if crowd is None or c["crowding_score"] > crowd["crowding_score"]:
                crowd, biggest = c, cand
        stats.append({"wallet": w, "fills": len(fs),
                      "notional": round(sum(x["notional"] for x in fs), 2),
                      "longs": sum(1 for x in fs if x["side"] == "long"),
                      "shorts": sum(1 for x in fs if x["side"] == "short"),
                      "symbols": sorted({x["symbol"] for x in fs}),
                      "biggest_fill": {"symbol": biggest["symbol"], "side": biggest["side"],
                                       "notional": round(biggest["notional"], 2)},
                      "crowding_score": crowd["crowding_score"], "verdict": crowd["verdict"], "buckets": crowd["buckets"],
                      "fast_followers": len(set(crowd["buckets"]["+0..1s"].get("wallets", [])) |
                                              set(crowd["buckets"]["+1..3s"].get("wallets", [])))})
    stats.sort(key=lambda x: -x["notional"])
    json.dump({"wallets": stats, "total_fills": len(store),
               "resolved_fills": sum(1 for f in store.values() if f.get("wallet"))},
              open(STATS, "w"), indent=2)
    print(f"fills stored: {len(store)} (+{new} new) | resolved this run: {resolved} | "
          f"fills with wallet: {sum(1 for f in store.values() if f.get('wallet'))} | wallets: {len(stats)}")
    for s in stats[:8]:
        print(f"  {s['wallet'][:12]}... fills={s['fills']:3d} notional=${s['notional']:>12,.0f} "
              f"score={s['crowding_score']:>5} fast={s['fast_followers']} {s['verdict'][:40]}")

if __name__ == "__main__":
    main()
