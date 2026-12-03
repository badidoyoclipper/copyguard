#!/usr/bin/env python3
"""
CopyGuard bot-scan (Day 5, pulled forward): targeted copy-bot hunting on perps.
For the biggest fill of each top wallet (per symbol), find fast (+0..3s)
same-direction follower fills, resolve THEIR wallets (targeted batch), and
count in how many distinct anchor events each follower wallet appears fast.
>=3 events = suspected dedicated copy bot (same rule as the spot census).
Output: data/bot_suspects.json
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from resolve import load_cache, save_cache, resolve_many

BASE = os.path.join(os.path.dirname(__file__), "..")
store = json.load(open(os.path.join(BASE, "data", "fills_store.json")))
stats = json.load(open(os.path.join(BASE, "data", "wallet_stats.json")))
cache = load_cache()
fills = list(store.values())
by_sym = {}
for f in fills: by_sym.setdefault(f["symbol"], []).append(f)

anchors = []
seen_wallet_sym = set()
for w in stats["wallets"][:12]:
    bf = w["biggest_fill"]
    k = (w["wallet"], bf["symbol"])
    if k in seen_wallet_sym: continue
    seen_wallet_sym.add(k)
    cand = [f for f in by_sym.get(bf["symbol"], []) if f.get("wallet") == w["wallet"]]
    if cand: anchors.append(max(cand, key=lambda x: x["notional"]))

events_fast_fills = []
for a in anchors:
    fast = [f for f in by_sym[a["symbol"]] if f["id"] != a["id"] and f["side"] == a["side"]
            and 0 <= f["ts"] - a["ts"] <= 3]
    events_fast_fills.append((a, fast))

targets = []
seen_sig = set()
for a, fast in events_fast_fills:
    for f in sorted(fast, key=lambda x: -x["notional"]):
        if not f.get("wallet") and f["id"] not in seen_sig:
            seen_sig.add(f["id"]); targets.append(f)
newly = resolve_many(targets, cache, limit=int(os.environ.get("CG_BOTSCAN_BATCH", "30")))
save_cache(cache)
for f in fills:
    if not f.get("wallet") and cache.get(f["id"]): f["wallet"] = cache[f["id"]]
json.dump(store, open(os.path.join(BASE, "data", "fills_store.json"), "w"))

from collections import Counter
c = Counter(); detail = {}
for a, fast in events_fast_fills:
    ws = {f["wallet"] for f in fast if f.get("wallet")}
    for w in ws:
        c[w] += 1
        detail.setdefault(w, []).append({"anchor_wallet": a.get("wallet"), "symbol": a["symbol"],
                                         "anchor_notional": round(a["notional"], 2)})
suspects = [{"wallet": w, "fast_events": n, "events": detail[w]} for w, n in c.most_common() if n >= 2]
out = {"anchors_examined": len(anchors), "newly_resolved": newly,
       "suspects_min2": suspects,
       "suspected_copy_bots_min3": [s for s in suspects if s["fast_events"] >= 3]}
json.dump(out, open(os.path.join(BASE, "data", "bot_suspects.json"), "w"), indent=2)
print(f"anchors: {len(anchors)} | targeted fast-follower fills: {len(targets)} | newly resolved: {newly}")
print("recurrence (wallet: fast events):", {w[:10]: n for w, n in c.most_common(8)})
print("suspects >=3 events:", [(s['wallet'][:12], s['fast_events']) for s in out["suspected_copy_bots_min3"]])
