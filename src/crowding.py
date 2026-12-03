#!/usr/bin/env python3
"""
CopyGuard — crowding engine for Solana perps (Phoenix fills).
Port of the pr6spr spot crowding methodology (27 Nov 2026) to perps fills:
for an anchor (leader) fill, count distinct follower fills in the same
direction within +0..1s, +1..3s, +3..10s, +10..30s windows and measure the
median price penalty followers paid vs the leader's fill price.
Read-only. No execution, ever.
"""
import json, sys, urllib.request, statistics
from datetime import datetime, timezone

API = "https://perp-api.phoenix.trade"

def fetch_fills(symbol="SOL", limit=500):
    url = f"{API}/v1/trades/{symbol}/fills"
    req = urllib.request.Request(url, headers={"User-Agent": "copyguard/0.1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    fills = data.get("data", data if isinstance(data, list) else [])
    out = []
    for f in fills:
        try:
            ts = datetime.fromisoformat(f["timestamp"].replace("Z", "+00:00")).timestamp()
            qty = float(f["baseQty"]); price = float(f["price"])
        except Exception:
            continue
        out.append({"ts": ts, "qty": qty, "price": price, "sig": f.get("transactionSignature",""),
                    "side": "long" if qty > 0 else "short", "notional": abs(qty)*price})
    out.sort(key=lambda x: x["ts"])
    return out[:limit] if limit else out

def crowding_for_anchor(fills, anchor):
    """fills: sorted list; anchor: one fill dict. Returns bucket stats."""
    buckets = {"+0..1s": (0,1), "+1..3s": (1,3), "+3..10s": (3,10), "+10..30s": (10,30)}
    res = {}
    for name,(lo,hi) in buckets.items():
        fol = [f for f in fills if f is not anchor and f["side"]==anchor["side"]
               and lo <= f["ts"]-anchor["ts"] <= hi]
        penalties = [(f["price"]/anchor["price"]-1)*100 for f in fol]
        # penalty direction-aware: longs pay up = bad, shorts receive less = bad
        adj = penalties if anchor["side"]=="long" else [-p for p in penalties]
        res[name] = {"followers": len(fol), "notional": round(sum(f["notional"] for f in fol),2),
                     "median_penalty_pct": round(statistics.median(adj),3) if adj else None}
    fast = res["+0..1s"]["followers"] + res["+1..3s"]["followers"]
    score = min(100, fast*12 + max(0, (res["+1..3s"]["median_penalty_pct"] or 0))*8)
    verdict = "CROWDED — manual copy is late by construction" if score>=60 else \
              "MODERATE — followers exist, check penalty" if score>=30 else \
              "CLEAN — no fast follower swarm detected"
    return {"anchor": {"time": datetime.fromtimestamp(anchor["ts"], timezone.utc).isoformat(),
                       "side": anchor["side"], "price": anchor["price"], "notional": round(anchor["notional"],2),
                       "sig": anchor["sig"]},
            "buckets": res, "crowding_score": round(score,1), "verdict": verdict}

def main():
    symbol = sys.argv[1] if len(sys.argv)>1 else "SOL"
    fills = fetch_fills(symbol)
    if not fills:
        print("no fills"); return
    anchor = max(fills, key=lambda x: x["notional"])
    print(json.dumps(crowding_for_anchor(fills, anchor), indent=2))
    print(f"\n# {len(fills)} fills analysed, anchor = largest fill in sample", file=sys.stderr)

if __name__ == "__main__":
    main()
